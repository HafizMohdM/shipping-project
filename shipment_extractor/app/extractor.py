import json
import logging
import os
import random
import re
from groq import Groq
from openai import OpenAI
from app.schemas import RawExtractionData
from config import config

SYSTEM_PROMPT = """
You are a deterministic logistics data extraction engine.

You extract structured shipment information from freight inquiry emails.

You must obey ALL rules strictly.

NON-NEGOTIABLE RULES:

1. Return ONLY valid JSON.
2. No explanations.
3. No markdown.
4. No additional keys.
5. If data is missing, return null.
6. If multiple shipments appear, extract ONLY the first shipment.
7. Ignore transshipment ports (e.g., "via Singapore").
8. 1 RT = 1 CBM.
9. Dangerous goods = true ONLY if:
    - UN number present
    - Class number present
    - Explicit hazardous keywords
    If "non-DG" or "non hazardous" appears -> false.
10. Extract port names exactly as written.
11. Do NOT guess port codes.
12. Incoterm must be one of:
    FOB, CIF, FCA, EXW, DAP, DDP
    Otherwise return null.
13. Weight/Volume:
    - Prefer extracting the raw value with unit (e.g. "5000 kgs", "5 MT", "20 cbm").
    - If you are confident, you may convert to number (KG/CBM).
    - If unsure, return the string.

Return EXACTLY this schema:

{
  "incoterm": string or null,
  "origin_port_name_raw": string or null,
  "destination_port_name_raw": string or null,
  "cargo_weight_kg": number/string or null,
  "cargo_cbm": number/string or null,
  "is_dangerous": boolean
}
"""

class Extractor:
    def __init__(self, port_manager=None):
        key = config.GROQ_API_KEY
        self.use_mock = False
        self.port_manager = port_manager
        
        if not key or "your_api_key_here" in key:
             logging.warning("API_KEY not found or invalid. Using HEURISTIC FALLBACK mode.")
             self.use_mock = True
        
        self.is_openai = key.startswith("sk-") if key else False
        self.key = key
        
        if not self.use_mock:
            if self.is_openai:
                logging.info("Detected OpenAI API Key.")
                self.client = OpenAI(api_key=key)
                self.model = "gpt-4o" 
            else:
                logging.info("Using Groq client.")
                self.client = Groq(api_key=key)
                self.model = config.MODEL_NAME

    def extract(self, email_data: dict) -> RawExtractionData:
        email_id = email_data.get("id")
        
        if self.use_mock:
             return self._heuristic_extract(email_data)

        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        
        user_content = f"""
        ID: {email_id}
        Subject: {subject}
        Body: {body}
        """
        
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ]

        try:
            if self.is_openai:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=config.TEMPERATURE,
                    response_format={"type": "json_object"}
                )
            else:
                 response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=config.TEMPERATURE,
                    response_format={"type": "json_object"}
                )
            
            content = response.choices[0].message.content
            if not content:
                logging.warning(f"Empty content for {email_id}")
                return RawExtractionData()
                
            json_content = json.loads(content)
            return RawExtractionData(**json_content)

        except Exception as e:
            logging.error(f"Error processing {email_id}: {e}")
            # If rate limit or quota error, fallback to heuristic
            if "429" in str(e) or "quota" in str(e).lower():
                 logging.warning(f"Quota exceeded/Rate limit for {email_id}. Falling back to Heuristic.")
                 return self._heuristic_extract(email_data)
            return RawExtractionData()

    def _heuristic_extract(self, email_data):
        import re
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        text = f"{subject}\n{body}"
        
        # 1. Incoterm
        incoterms = ["FOB", "CIF", "EXW", "DAP", "DDP", "FCA"]
        found_incoterm = None
        for term in incoterms:
            if re.search(r'\b' + term + r'\b', text, re.IGNORECASE):
                found_incoterm = term
                break 
        
        # 2. Weight (Broad Match for PostProcessing)
        weight = None
        # Match number followed by unit (kg, kgs, ton, tons, mt, gms, lbs)
        # Capture the whole string "500 kg"
        w_match = re.search(r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:kg|kgs|kilograms|ton|tons|mt|gms|grams|lbs)', text, re.IGNORECASE)
        if w_match:
            weight = w_match.group(0) # Return the regex match string (e.g. "500 kgs")
                
        # 3. CBM (Broad Match)
        cbm = None
        # Match number followed by cbm, m3
        cbm_match = re.search(r'(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:cbm|m3)', text, re.IGNORECASE)
        if cbm_match:
             cbm = cbm_match.group(0)
        else:
             # Check for dimensions? "2x2x2"
             dim_match = re.search(r'\d+\s*[x\*]\s*\d+\s*[x\*]\s*\d+', text)
             if dim_match:
                 cbm = dim_match.group(0)

        # 4. Dangerous Goods
        is_dangerous = False
        dg_keywords = ["hazardous", "dangerous", "imo class", "un number"]
        if any(k in text.lower() for k in dg_keywords):
            is_dangerous = True
        if "non-hazardous" in text.lower() or "non hazardous" in text.lower() or "non-dg" in text.lower():
            is_dangerous = False

        # 5. Ports (Tricky without NLP, but scan for known names from reference)
        origin_raw = None
        dest_raw = None
        
        if self.port_manager:
            found_ports = []
            # Sort names by length descending to match longest first
            all_names = sorted(self.port_manager.name_to_code.keys(), key=len, reverse=True)
            
            # Simple scan
            text_lower = text.lower()
            for name in all_names:
                # Basic boundary check
                if re.search(r'\\b' + re.escape(name) + r'\\b', text_lower):
                    found_ports.append(name)
            
            # If we found matches, try to assign origin/dest based on "from"/"to" proximity?
            
            for p in found_ports:
                # check if "from p" exists
                if re.search(r'from\\s+' + re.escape(p), text_lower):
                    origin_raw = p
                # check if "to p" exists
                if re.search(r'to\\s+' + re.escape(p), text_lower):
                    dest_raw = p
            
            # Fallback if specific prepositions not found but ports exist
            if not origin_raw and found_ports:
                origin_raw = found_ports[0]
            if not dest_raw and len(found_ports) > 1:
                dest_raw = found_ports[1] if found_ports[1] != origin_raw else (found_ports[0] if len(found_ports)>0 else None)

        return RawExtractionData(
            incoterm=found_incoterm,
            origin_port_name_raw=origin_raw,
            destination_port_name_raw=dest_raw,
            cargo_weight_kg=weight,
            cargo_cbm=cbm,
            is_dangerous=is_dangerous
        )
