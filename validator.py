import re
from typing import Optional, Union

from schemas import ProcessedShipmentData


"""
validator.py

Strict normalization and validation logic.
Does NOT perform port mapping.
Does NOT recalculate product_line.
"""


# ============================================================
# VALID INCOTERMS
# ============================================================

VALID_INCOTERMS = {
    "FOB", "CIF", "CFR", "EXW",
    "DDP", "DAP", "FCA", "CPT",
    "CIP", "DPU"
}


# ============================================================
# NORMALIZE WEIGHT
# ============================================================

def normalize_weight(raw_weight: Union[str, float, int, None]) -> Optional[float]:

    if raw_weight is None:
        return None

    if isinstance(raw_weight, (int, float)):
        if raw_weight < 0:
            return None
        return float(raw_weight)

    s = str(raw_weight).lower().strip()

    if s in {"tbd", "n/a", "na", "unknown", "to be confirmed"}:
        return None

    s = s.replace(",", "")

    match = re.search(r'([\d\.]+)', s)

    if not match:
        return None

    val = float(match.group(1))

    if "tons" in s or "ton" in s or "mt" in s:
        val *= 1000.0

    elif "gms" in s or "grams" in s:
        val /= 1000.0

    elif "lbs" in s or "pounds" in s:
        val *= 0.453592

    if val < 0:
        return None

    return round(val, 2)


# ============================================================
# NORMALIZE VOLUME
# ============================================================

def normalize_volume(raw_vol: Union[str, float, int, None]) -> Optional[float]:

    if raw_vol is None:
        return None

    if isinstance(raw_vol, (int, float)):
        if raw_vol < 0:
            return None
        return float(raw_vol)

    s = str(raw_vol).lower().strip()

    if s in {"tbd", "n/a", "na", "unknown", "to be confirmed"}:
        return None

    s = s.replace(",", "")

    # Dimensions pattern L x W x H
    dim_match = re.search(
        r'([\d\.]+)\s*[x\*]\s*([\d\.]+)\s*[x\*]\s*([\d\.]+)',
        s
    )

    if dim_match:

        try:

            l = float(dim_match.group(1))
            w = float(dim_match.group(2))
            h = float(dim_match.group(3))

            volume = l * w * h

            # Heuristic: cm³ → convert to CBM
            if volume > 1000:
                volume /= 1_000_000

            return round(volume, 2)

        except:
            return None

    match = re.search(r'([\d\.]+)', s)

    if not match:
        return None

    val = float(match.group(1))

    if val < 0:
        return None

    return round(val, 2)


# ============================================================
# INCOTERM DEFAULT AND VALIDATION
# ============================================================

def default_incoterm(current: Optional[str]) -> str:

    if not current:
        return "FOB"

    term = current.strip().upper()

    if term not in VALID_INCOTERMS:
        return "FOB"

    return term


# ============================================================
# PRODUCT LINE LOGIC
# ============================================================

def determine_product_line(
    origin_port_code: Optional[str],
    destination_port_code: Optional[str]
) -> Optional[str]:

    if destination_port_code and destination_port_code.startswith("IN"):
        return "pl_sea_import_lcl"

    if origin_port_code and origin_port_code.startswith("IN"):
        return "pl_sea_export_lcl"

    return None


# ============================================================
# FINAL VALIDATION
# ============================================================

def validate(mapped: ProcessedShipmentData) -> ProcessedShipmentData:

    # Normalize weight
    mapped.cargo_weight_kg = normalize_weight(
        mapped.cargo_weight_kg
    )

    # Normalize volume
    mapped.cargo_cbm = normalize_volume(
        mapped.cargo_cbm
    )

    # Normalize incoterm
    mapped.incoterm = default_incoterm(
        mapped.incoterm
    )

    # Ensure dangerous goods is boolean
    mapped.is_dangerous = bool(mapped.is_dangerous)

    # DO NOT MODIFY product_line here

    # DO NOT MODIFY port_code or port_name

    return mapped
