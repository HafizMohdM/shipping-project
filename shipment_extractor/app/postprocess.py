import re
from typing import Union
from app.schemas import RawExtractionData, ExtractionResult
from app.ports import PortManager

class PostProcessor:
    def __init__(self, port_manager: PortManager):
        self.port_manager = port_manager

    def normalize_weight(self, raw_weight: Union[str, float, None]) -> float:
        if raw_weight is None:
            return None
        
        if isinstance(raw_weight, (int, float)):
            return float(raw_weight)
            
        # String processing
        s = str(raw_weight).lower().strip().replace(",", "")
        
        # Regex to find number
        match = re.search(r'([\d\.]+)', s)
        if not match:
            return None
            
        val = float(match.group(1))
        
        # Units
        if "tons" in s or "ton" in s or "mt" in s:
            return val * 1000.0
        if "gms" in s or "grams" in s:
            return val / 1000.0
        if "lbs" in s or "pounds" in s:
            return val * 0.453592
            
        # Default assume KG if just number or explicit KG found/implied
        return val

    def normalize_volume(self, raw_vol: Union[str, float, None]) -> float:
        if raw_vol is None:
            return None
            
        if isinstance(raw_vol, (int, float)):
             return float(raw_vol)
        
        s = str(raw_vol).lower().strip().replace(",", "")
        
        # Check for dimensions (LxWxH) e.g. "2x2x2"
        # 100x100x100 cm -> CBM = (L*W*H)/1,000,000 if cm? 
        # Requirement says "If dimensions given (LkWxH in meters) -> calculate CBM"
        # We assume meter if not specified, or checks context.
        # Simple heuristic: x separated numbers
        dim_match = re.search(r'([\d\.]+)\s*[x\*]\s*([\d\.]+)\s*[x\*]\s*([\d\.]+)', s)
        if dim_match:
            try:
                l, w, h = float(dim_match.group(1)), float(dim_match.group(2)), float(dim_match.group(3))
                # Check if cm vs m? Usually CBM < 50-100. If 100*100*100 = 1000000, likely CM.
                vol = l * w * h
                if vol > 100: # heuristic: probably cm3
                    return vol / 1000000.0
                return vol
            except:
                pass
        
        # Standard extraction
        match = re.search(r'([\d\.]+)', s)
        if not match:
            return None
        
        val = float(match.group(1))
        return val

    def process(self, email_id: str, raw_data: RawExtractionData) -> ExtractionResult:
        
        # Normalize Numeric Fields
        weight = self.normalize_weight(raw_data.cargo_weight_kg)
        volume = self.normalize_volume(raw_data.cargo_cbm)

        result = ExtractionResult(
            id=email_id,
            incoterm=raw_data.incoterm,
            cargo_weight_kg=weight,
            cargo_cbm=volume,
            is_dangerous=raw_data.is_dangerous
        )

        # 1. Resolve Ports (Raw Name -> Code & Canonical Name)
        if raw_data.origin_port_name_raw:
            code, name = self.port_manager.find_port(raw_data.origin_port_name_raw)
            result.origin_port_code = code
            result.origin_port_name = name
        
        if raw_data.destination_port_name_raw:
            code, name = self.port_manager.find_port(raw_data.destination_port_name_raw)
            result.destination_port_code = code
            result.destination_port_name = name

        # 2. Product Line Rules
        dest_code = result.destination_port_code
        origin_code = result.origin_port_code

        if dest_code and dest_code.startswith("IN"):
            result.product_line = "pl_sea_import_lcl"
        elif origin_code and origin_code.startswith("IN"):
            result.product_line = "pl_sea_export_lcl"
        else:
            # Default fallback if codes missing or not India-related detected
            result.product_line = "pl_sea_import_lcl"
            
        # 3. Incoterm Default
        if not result.incoterm or result.incoterm.strip() == "":
            result.incoterm = "FOB"
        else:
            result.incoterm = result.incoterm.upper()
            
        return result
