import json
import difflib
import re
from typing import Tuple, Optional, Dict
from shipment_extractor.config.settings import settings
from shipment_extractor.utils.logger import setup_logger

logger = setup_logger(__name__)

class PortMapper:
    """
    Maps raw port names to UN/LOCODE using exact, substring, and fuzzy matching.
    """
    def __init__(self):
        self.name_to_code: Dict[str, str] = {} # "chennai" -> "INMAA"
        self.code_to_canonical: Dict[str, str] = {} # "INMAA" -> "Chennai"
        self.normalized_ref_names: list = []
        self._load_data()

    def _load_data(self):
        try:
            with open(settings.PORT_REFERENCE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            for item in data:
                code = item.get("code")
                name = item.get("name")
                if code and name:
                    self.code_to_canonical[code] = name
                    
                    # Clean and map
                    clean = self._clean_name(name)
                    if clean:
                         self.name_to_code[clean] = code
                    self.name_to_code[name.lower()] = code
                    
            self.normalized_ref_names = list(self.name_to_code.keys())
            logger.info(f"Loaded {len(self.name_to_code)} port mappings.")
            
        except Exception as e:
            logger.error(f"Failed to load port data: {e}")

    def _clean_name(self, name: str) -> str:
        if not name: return ""
        name = name.lower()
        keywords = ["port of", "port", "airport", "international", "harbor", "harbour"]
        for k in keywords:
            name = name.replace(k, "")
        name = re.sub(r'[^a-z\s]', ' ', name)
        return " ".join(name.split())

    def find_port(self, raw_name: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Returns (code, canonical_name)
        """
        if not raw_name:
            return None, None
            
        clean_input = self._clean_name(raw_name)
        if not clean_input:
            return None, None
            
        # 1. Exact
        if clean_input in self.name_to_code:
            code = self.name_to_code[clean_input]
            return code, self.code_to_canonical.get(code)
            
        # 2. Substring
        best_match = None
        longest_len = 0
        for name_key in self.name_to_code:
            if name_key in clean_input or (len(clean_input) > 4 and clean_input in name_key):
                if len(name_key) > longest_len:
                    longest_len = len(name_key)
                    best_match = name_key
        
        if best_match:
             code = self.name_to_code[best_match]
             return code, self.code_to_canonical.get(code)

        # 3. Fuzzy (cutoff 0.8)
        matches = difflib.get_close_matches(clean_input, self.normalized_ref_names, n=1, cutoff=0.8)
        if matches:
            code = self.name_to_code[matches[0]]
            return code, self.code_to_canonical.get(code)
            
        return None, None

    def get_code(self, name: str) -> Optional[str]:
        """
        Helper to get just the code for a port name.
        """
        code, _ = self.find_port(name)
        return code
