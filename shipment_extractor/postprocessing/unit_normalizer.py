import re
from typing import Optional, Union

def normalize_weight(raw_weight: Union[str, float, None]) -> Optional[float]:
    """
    Normalizes weight to kg.
    Handles: "5 MT", "5000 kgs", "5 tons", "10,000 lbs"
    """
    if raw_weight is None:
        return None
    
    if isinstance(raw_weight, (int, float)):
        return float(raw_weight)
        
    s = str(raw_weight).lower().strip().replace(",", "")
    
    match = re.search(r'([\d\.]+)', s)
    if not match:
        return None
        
    val = float(match.group(1))
    
    if "tons" in s or "ton" in s or "mt" in s:
        return val * 1000.0
    if "gms" in s or "grams" in s:
        return val / 1000.0
    if "lbs" in s or "pounds" in s:
        return val * 0.453592
        
    return val

def normalize_volume(raw_vol: Union[str, float, None]) -> Optional[float]:
    """
    Normalizes volume to CBM.
    Handles: "12 cbm", "12 m3", "2x2x2"
    """
    if raw_vol is None:
        return None
        
    if isinstance(raw_vol, (int, float)):
            return float(raw_vol)
    
    s = str(raw_vol).lower().strip().replace(",", "")
    
    # Dimensions (LxWxH)
    dim_match = re.search(r'([\d\.]+)\s*[x\*]\s*([\d\.]+)\s*[x\*]\s*([\d\.]+)', s)
    if dim_match:
        try:
            l, w, h = float(dim_match.group(1)), float(dim_match.group(2)), float(dim_match.group(3))
            vol = l * w * h
            if vol > 100: # heuristic: probably cm3
                return vol / 1000000.0
            return vol
        except:
            pass
    
    match = re.search(r'([\d\.]+)', s)
    if not match:
        return None
    
    return float(match.group(1))
