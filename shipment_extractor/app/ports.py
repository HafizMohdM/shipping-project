from pathlib import Path
from app.utils import load_json
import logging

class PortManager:
    def __init__(self, reference_file: Path):
        self.reference_data = load_json(reference_file)
        self.code_to_canonical = self._build_code_map()
        self.name_to_code = self._build_name_map()

import difflib
import re

class PortManager:
    def __init__(self, reference_file: Path):
        self.reference_data = load_json(reference_file)
        self.code_to_canonical = self._build_code_map()
        self.name_to_code = self._build_name_map()
        # Create a list of normalized names for fuzzy matching
        self.normalized_ref_names = list(self.name_to_code.keys())

    def _build_code_map(self):
        mapping = {}
        for item in self.reference_data:
            code = item.get("code")
            name = item.get("name")
            if code and code not in mapping:
                mapping[code] = name
        return mapping

    def _build_name_map(self):
        mapping = {}
        for item in self.reference_data:
            code = item.get("code")
            name = item.get("name")
            if name:
                # Store cleaned version as key
                clean_name = self._clean_port_name(name)
                # Map cleaned name to code
                if clean_name:
                    mapping[clean_name] = code
                # Also map original lower for exact fallback
                mapping[name.lower()] = code
        return mapping

    def _clean_port_name(self, name: str) -> str:
        if not name:
            return ""
        name = name.lower()
        # Remove common suffixes/prefixes
        keywords = ["port of", "port", "airport", "international", "harbor", "harbour"]
        for k in keywords:
            name = name.replace(k, "")
        
        # Remove extra whitespace and special chars
        name = re.sub(r'[^a-z\s]', ' ', name)
        return " ".join(name.split())

    def find_port(self, raw_name: str):
        """
        Find best matching port using strict rules then fuzzy matching.
        """
        if not raw_name:
            return None, None
            
        cleaned_input = self._clean_port_name(raw_name)
        if not cleaned_input:
            return None, None

        # 1. Exact Match (on cleaned or raw lower)
        if cleaned_input in self.name_to_code:
            code = self.name_to_code[cleaned_input]
            return code, self.code_to_canonical.get(code)
        
        raw_lower = raw_name.lower().strip()
        if raw_lower in self.name_to_code:
            code = self.name_to_code[raw_lower]
            return code, self.code_to_canonical.get(code)
            
        # 2. Substring Match (if exact match fails)
        # Check if any port name is a substring of input, or vice versa
        # Prefer longer matches
        best_match = None
        longest_len = 0
        
        for name_key in self.name_to_code:
            if name_key in cleaned_input or (len(cleaned_input) > 4 and cleaned_input in name_key):
                if len(name_key) > longest_len:
                    longest_len = len(name_key)
                    best_match = name_key
        
        if best_match:
             code = self.name_to_code[best_match]
             return code, self.code_to_canonical.get(code)

        # 3. Fuzzy Match (> 80% similarity)
        # Using difflib.get_close_matches but with manual ratio check for strictness
        matches = difflib.get_close_matches(cleaned_input, self.normalized_ref_names, n=1, cutoff=0.8)
        if matches:
            code = self.name_to_code[matches[0]]
            return code, self.code_to_canonical.get(code)

        # 4. Fallback: Check if user provided code directly
        if raw_name.upper() in self.code_to_canonical:
             code = raw_name.upper()
             return code, self.code_to_canonical[code]

        return None, None

    def get_reference_list(self):
        return self.reference_data
