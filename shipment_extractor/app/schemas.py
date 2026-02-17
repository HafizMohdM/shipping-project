from typing import Optional, List, Union
from pydantic import BaseModel, Field

class RawExtractionData(BaseModel):
    incoterm: Optional[str] = Field(None, description="The incoterm extracted (FOB, CIF, etc.)")
    origin_port_name_raw: Optional[str] = Field(None, description="The raw origin port name extracted from text")
    destination_port_name_raw: Optional[str] = Field(None, description="The raw destination port name extracted from text")
    cargo_weight_kg: Union[float, str, None] = Field(None, description="The weight of the cargo")
    cargo_cbm: Union[float, str, None] = Field(None, description="The volume of the cargo")
    is_dangerous: Optional[bool] = Field(False, description="Whether the cargo is dangerous goods or not")

class ExtractionResult(BaseModel):
    id: str = Field(description="The email ID")
    product_line: Optional[str] = Field(None, description="The product line identified")
    origin_port_code: Optional[str] = Field(None, description="The 5-letter UN/LOCODE for the origin port")
    origin_port_name: Optional[str] = Field(None, description="The canonical name of the origin port")
    destination_port_code: Optional[str] = Field(None, description="The 5-letter UN/LOCODE for the destination port")
    destination_port_name: Optional[str] = Field(None, description="The canonical name of the destination port")
    incoterm: Optional[str] = Field("FOB", description="The incoterm extracted")
    cargo_weight_kg: Optional[float] = Field(None, description="The weight of the cargo in kg")
    cargo_cbm: Optional[float] = Field(None, description="The volume of the cargo in CBM")
    is_dangerous: Optional[bool] = Field(False, description="Whether the cargo is dangerous goods")
