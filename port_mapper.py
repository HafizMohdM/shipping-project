import json
import re
from typing import Tuple, Optional, Dict, List

from utils import settings, setup_logger
from schemas import RawShipmentData, ProcessedShipmentData
from validator import normalize_weight, normalize_volume, default_incoterm


logger = setup_logger(__name__)


class PortMapper:
    """
    Maps raw port names to UN/LOCODE using aggressive normalization
    and safe substring matching.
    """

    def __init__(self):

        self.code_to_canonical: Dict[str, str] = {}

        # List of tuples: (normalized_name, code, canonical_name)
        self.reference_ports: List[Tuple[str, str, str]] = []

        self._load_data()


    # ============================================================
    # STRONG NORMALIZATION
    # ============================================================

    def _normalize(self, text: Optional[str]) -> Optional[str]:

        if not text:
            return None

        text = text.lower()

        # Remove common shipping noise words
        noise_words = [
            "port of",
            "seaport",
            "sea port",
            "airport",
            "harbour",
            "harbor",
            "terminal",
            "term",
            "india",
            "city",
            "area",
            "zone"
        ]

        for noise in noise_words:
            text = text.replace(noise, "")

        # Remove punctuation
        text = re.sub(r'[^\w\s]', ' ', text)

        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        return text


    # ============================================================
    # LOAD REFERENCE DATA
    # ============================================================

    def _load_data(self):

        try:

            with open(settings.PORT_REFERENCE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)

            for item in data:

                code = item.get("code")
                name = item.get("name")

                if not code or not name:
                    continue

                canonical_name = name.strip()

                normalized = self._normalize(canonical_name)

                if not normalized:
                    continue

                self.code_to_canonical[code] = canonical_name

                self.reference_ports.append(
                    (normalized, code, canonical_name)
                )

            logger.info(f"Loaded {len(self.reference_ports)} port mappings.")

        except Exception as e:

            logger.error(f"Port reference load failed: {e}")


    # ============================================================
    # SAFE MATCHING LOGIC
    # ============================================================

    def find_port(self, raw_name: Optional[str]) -> Tuple[Optional[str], Optional[str]]:

        if not raw_name:
            return None, None

        clean_input = self._normalize(raw_name)

        if not clean_input:
            return None, None

        best_match = None
        best_score = 0

        for ref_clean, code, canonical in self.reference_ports:

            # Exact match (highest priority)
            if clean_input == ref_clean:
                return code, canonical

            # Contains matching
            if ref_clean in clean_input:

                score = len(ref_clean)

                if score > best_score:
                    best_score = score
                    best_match = (code, canonical)

            elif clean_input in ref_clean and len(clean_input) > 3:

                score = len(clean_input)

                if score > best_score:
                    best_score = score
                    best_match = (code, canonical)

        if best_match:
            return best_match

        return None, None


    # ============================================================
    # MAIN PORT MAPPING FUNCTION
    # ============================================================

    def map_ports(self, raw: RawShipmentData) -> ProcessedShipmentData:

        origin_code, origin_canonical = self.find_port(
            raw.origin_port_name
        )

        destination_code, destination_canonical = self.find_port(
            raw.destination_port_name
        )

        # Normalize other fields
        weight = normalize_weight(raw.cargo_weight_kg)

        volume = normalize_volume(raw.cargo_cbm)

        incoterm = default_incoterm(raw.incoterm)

        return ProcessedShipmentData(

            id="",

            product_line=None,

            origin_port_code=origin_code,

            origin_port_name=origin_canonical,

            destination_port_code=destination_code,

            destination_port_name=destination_canonical,

            incoterm=incoterm,

            cargo_weight_kg=weight,

            cargo_cbm=volume,

            is_dangerous=bool(raw.is_dangerous)
        )
