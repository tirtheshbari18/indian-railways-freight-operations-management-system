from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel


class TerminalCreate(BaseModel):
    code: str = Field(min_length=2, max_length=24, pattern=r"^[A-Z0-9-]+$")
    name: str = Field(min_length=3, max_length=140)
    terminal_type: Literal["GOODS_SHED", "PRIVATE_SIDING", "ICD", "YARD"]
    zone_code: str = Field(min_length=2, max_length=16)
    division_code: str = Field(min_length=2, max_length=16)
    state: str = Field(min_length=2, max_length=64)
    capacity_rakes: int = Field(ge=1, le=50)
    loading_bays: int = Field(ge=1, le=30)
    latitude: float = Field(ge=6.0, le=38.0)
    longitude: float = Field(ge=68.0, le=98.0)


class TerminalOut(ORMModel):
    id: int
    code: str
    name: str
    terminal_type: str
    zone_code: str
    division_code: str
    state: str
    capacity_rakes: int
    loading_bays: int
    latitude: float
    longitude: float
    is_synthetic: bool
    created_at: datetime


class TerminalWorkloadOut(TerminalOut):
    active_rakes_count: int
    available_wagons_count: int
    sick_wagons_count: int
    active_consignments_count: int
    utilization_pct: float


class PartyCreate(BaseModel):
    party_code: str = Field(min_length=3, max_length=32, pattern=r"^[A-Z0-9-]+$")
    name: str = Field(min_length=3, max_length=160)
    party_type: Literal["CONSIGNOR", "CONSIGNEE", "BOTH"]
    gstin: str = Field(min_length=15, max_length=24)
    contact_person: str = Field(min_length=2, max_length=100)
    contact_email: EmailStr
    contact_phone: str = Field(min_length=8, max_length=32)
    city: str = Field(min_length=2, max_length=80)
    credit_tier: Literal["STANDARD", "PRIORITY_CREDIT", "PREPAID"] = "STANDARD"


class PartyOut(ORMModel):
    id: int
    party_code: str
    name: str
    party_type: str
    gstin: str
    contact_person: str
    contact_email: str
    contact_phone: str
    city: str
    credit_tier: str
    is_active: bool
    is_masked: bool = False
    created_at: datetime


class CommodityOut(ORMModel):
    id: int
    code: str
    name: str
    category: str
    tariff_class: str
    standard_rate_per_tonne_km: float
    loading_norm_tonnes_per_wagon: float
    hazardous: bool
    created_at: datetime
