from typing import Optional, Union, List
from pydantic import BaseModel, Field, field_validator

class RawShipmentData(BaseModel):
    """
    Schema for raw data extracted by LLM.
    Strings are allowed for weight/volume to enable downstream normalization.
    """
    incoterm: Optional[str] = Field(None, description="The incoterm extracted (FOB, CIF, etc.)")
    origin_port_name_raw: Optional[str] = Field(None, description="Raw origin port name")
    destination_port_name_raw: Optional[str] = Field(None, description="Raw destination port name")
    cargo_weight_kg: Union[float, str, None] = Field(None, description="Weight (number or string with unit)")
    cargo_cbm: Union[float, str, None] = Field(None, description="Volume (number or string with unit)")
    is_dangerous: Optional[bool] = Field(False, description="Dangerous goods flag")

class ProcessedShipmentData(BaseModel):
    """
    Schema for fully processed and normalized data.
    """
    id: str
    product_line: Optional[str] = None
    origin_port_code: Optional[str] = None
    origin_port_name: Optional[str] = None
    destination_port_code: Optional[str] = None
    destination_port_name: Optional[str] = None
    incoterm: Optional[str] = None
    cargo_weight_kg: Optional[float] = None
    cargo_cbm: Optional[float] = None
    is_dangerous: bool = False

    class Config:
        from_attributes = True
