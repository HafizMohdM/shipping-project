import json
import time
import re
from typing import Optional, Dict, Any
import logging
from groq import Groq
from openai import OpenAI

from shipment_extractor.config.settings import settings
from shipment_extractor.utils.logger import setup_logger
from shipment_extractor.validation.schema import RawShipmentData

logger = setup_logger(__name__)

SYSTEM_PROMPT = """
You are a deterministic logistics data extraction engine.
Return ONLY valid JSON. No markdown. No explanations.

EXTRACT RAW VALUES. Do not convert units.
If weight is "5 MT", return "5 MT".
If volume is "10 packages", return null (only extract CBM/M3/Dimensions).

Schema:
{
  "incoterm": string (FOB, CIF, EXW, DAP, DDP, FCA) or null,
  "origin_port_name_raw": string or null,
  "destination_port_name_raw": string or null,
  "cargo_weight_kg": string/number or null,
  "cargo_cbm": string/number or null,
  "is_dangerous": boolean
}

Rules:
1. Extract port names exactly as written.
2. Dangerous goods = true ONLY if explicit (UN number, Class, "Hazardous").
3. Ignore "Via" ports.
"""

class LLMExtractor:
    def __init__(self, port_mapper=None):
        self.client = self._init_client()
        self.model = settings.MODEL_NAME
        self.port_mapper = port_mapper
        self.quota_exceeded = False # Circuit breaker

    def _init_client(self):
        """Initializes API client based on available keys."""
        if settings.OPENAI_API_KEY.startswith("sk-"):
            logger.info("Using OpenAI Client")
            return OpenAI(api_key=settings.OPENAI_API_KEY)
        elif settings.GROQ_API_KEY:
            logger.info("Using Groq Client")
            return Groq(api_key=settings.GROQ_API_KEY)
        else:
            logger.warning("No valid API Key found. Extraction will fail or use mock.")
            return None

    def extract(self, text: str) -> RawShipmentData:
        """
        Hybrid Extraction Strategy:
        1. Run Heuristic Extraction first.
        2. Check for missing critical fields (Origin, Destination).
        3. If critical fields missing, call LLM to fill gaps (with strict rate limit handling).
        4. Merge results (Heuristic takes precedence for strict fields).
        """
        # 1. Heuristic First
        heuristic_data = self._heuristic_extract(text)
        
        # Check if we need LLM
        # Critical fields: Origin, Destination
        # Product line is derived from ports, so ports are key.
        missing_critical = not (heuristic_data.origin_port_name_raw and heuristic_data.destination_port_name_raw)
        
        if not missing_critical:
            logger.info("Heuristic extraction sufficient. Skipping LLM.")
            return heuristic_data

        if not self.client:
            logger.warning("Client not initialized. Returning Heuristic data only.")
            return heuristic_data
            
        if self.quota_exceeded:
            logger.warning("Quota previously exceeded. Skipping LLM call.")
            return heuristic_data

        # 2. LLM Call (for missing fields)
        logger.info("Critical fields missing. calling LLM...")
        llm_data = None
        
        retry_count = 0
        backoff = settings.RETRY_DELAY # Start at 2s

        while retry_count <= settings.MAX_RETRIES:
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": text}
                    ],
                    temperature=settings.TEMPERATURE,
                    max_tokens=600, # Limit generation
                    response_format={"type": "json_object"}
                )
                
                content = response.choices[0].message.content
                if not content:
                     raise ValueError("Empty response from LLM")
                
                # FIX: Parse JSON properly
                data = json.loads(content)
                
                if isinstance(data, list):
                    data = data[0] if data else {}
                
                llm_data = RawShipmentData(**data)
                break # Success

            except Exception as e:
                error_msg = str(e).lower()
                logger.error(f"LLM Failed (Attempt {retry_count+1}/{settings.MAX_RETRIES + 1}): {e}")
                
                if "rate limit" in error_msg or "429" in error_msg:
                    if retry_count == settings.MAX_RETRIES:
                        logger.error("Max retries reached. Setting Circuit Breaker. Fallback to Heuristic.")
                        self.quota_exceeded = True
                        break
                    
                    sleep_time = backoff * (2 ** retry_count) # 2s, 4s, 8s...
                    logger.warning(f"Rate Limit Hit. Sleeping {sleep_time}s...")
                    time.sleep(sleep_time)
                    retry_count += 1
                else:
                    logger.error("Non-retriable error. Fallback to Heuristic.")
                    break
        
        # 3. Merge Logic
        if llm_data:
            return self._merge_results(heuristic_data, llm_data)
        
        return heuristic_data

    def _merge_results(self, heuristic: RawShipmentData, llm: RawShipmentData) -> RawShipmentData:
        """
        Merges Heuristic and LLM data.
        Rule: Heuristic is authoritative for Weight, Volume, Incoterm, DG.
              LLM is used for Ports if Heuristic missed them.
        """
        return RawShipmentData(
            incoterm=heuristic.incoterm or llm.incoterm,
            # Prefer Heuristic ports if found (likely high confidence exact match), else LLM
            origin_port_name_raw=heuristic.origin_port_name_raw or llm.origin_port_name_raw,
            destination_port_name_raw=heuristic.destination_port_name_raw or llm.destination_port_name_raw,
            # Strict Heuristic Authority for these (as per requirements)
            cargo_weight_kg=heuristic.cargo_weight_kg, 
            cargo_cbm=heuristic.cargo_cbm,
            is_dangerous=heuristic.is_dangerous # Heuristic already defaults False/True safely
        )

    def _heuristic_extract(self, text: str) -> RawShipmentData:
        """
        Simple regex-based fallback if LLM fails.
        """
        logger.info("Running heuristic extraction.")
        
        # Incoterm
        incoterms = ["FOB", "CIF", "EXW", "DAP", "DDP", "FCA"]
        found_incoterm = None
        for term in incoterms:
            if re.search(r'\b' + term + r'\b', text, re.IGNORECASE):
                found_incoterm = term
                break 

        # Weight
        weight = None
        w_match = re.search(r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:kg|kgs|kilograms|ton|tons|mt|gms|grams|lbs)', text, re.IGNORECASE)
        if w_match:
            weight = w_match.group(0)

        # CBM
        cbm = None
        cbm_match = re.search(r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:cbm|m3)', text, re.IGNORECASE)
        if cbm_match:
             cbm = cbm_match.group(0)
        else:
             dim_match = re.search(r'\d+\s*[x\*]\s*\d+\s*[x\*]\s*\d+', text)
             if dim_match:
                 cbm = dim_match.group(0)

        # DG
        is_dangerous = any(k in text.lower() for k in ["hazardous", "dangerous", "imo class", "un number"])
        if "non-hazardous" in text.lower(): is_dangerous = False

        # Ports (Scan using PortMapper)
        origin_raw = None
        dest_raw = None
        
        if self.port_mapper:
            found_ports = []
            # Sort names by length descending
            all_names =  sorted(self.port_mapper.name_to_code.keys(), key=len, reverse=True)
            
            text_lower = text.lower()
            # Optimization: check if any from strict list appear
            # Iterate all is slow, but robust for fallback
            for name in all_names:
                if re.search(r'\b' + re.escape(name) + r'\b', text_lower):
                    found_ports.append(name)
            
            logger.info(f"debug: found_ports: {found_ports}")

            for p in found_ports:
                if re.search(r'from\s+' + re.escape(p), text_lower) or re.search(r'origin\W+' + re.escape(p), text_lower) or re.search(r'pol\W+' + re.escape(p), text_lower):
                    origin_raw = p
                if re.search(r'to\s+' + re.escape(p), text_lower) or re.search(r'dest\W+' + re.escape(p), text_lower) or re.search(r'pod\W+' + re.escape(p), text_lower):
                    dest_raw = p
            
            if not origin_raw and found_ports:
                origin_raw = found_ports[0]
            if not dest_raw and len(found_ports) > 1:
                # If distinct
                if found_ports[1] != origin_raw:
                    dest_raw = found_ports[1]
                elif len(found_ports) > 0:
                     # fallback
                     pass

        return RawShipmentData(
            incoterm=found_incoterm,
            origin_port_name_raw=origin_raw,
            destination_port_name_raw=dest_raw,
            cargo_weight_kg=weight,
            cargo_cbm=cbm,
            is_dangerous=is_dangerous
        )
