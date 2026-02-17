from typing import Optional

def determine_product_line(origin_code: Optional[str], dest_code: Optional[str]) -> str:
    """
    Determines product line based on port codes.
    Default: pl_sea_import_lcl
    """
    if dest_code and dest_code.startswith("IN"):
        return "pl_sea_import_lcl"
    elif origin_code and origin_code.startswith("IN"):
        return "pl_sea_export_lcl"
        
    return "pl_sea_import_lcl"

def default_incoterm(current: Optional[str]) -> str:
    if not current or not current.strip():
        return "FOB"
    return current.upper()
