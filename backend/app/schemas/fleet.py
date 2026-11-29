from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel
from app.schemas.master_data import TerminalOut

WagonType = Literal["BOXN", "BCN", "BCNA", "BTPN", "BLC", "BRN"]
WagonStatus = Literal["AVAILABLE", "ALLOCATED", "LOADING", "IN_TRANSIT", "UNLOADING", "SICK_LINE"]
RakeStatus = Literal[
    "FORMING", "LOADED", "DISPATCHED", "IN_TRANSIT", "ARRIVED", "UNLOADED", "RELEASED"
]
TractionType = Literal["ELECTRIC", "DIESEL", "UNASSIGNED"]


class WagonCreate(BaseModel):
    wagon_number: str = Field(min_length=5, max_length=40, pattern=r"^[A-Z0-9-]+$")
    wagon_type: WagonType
    tare_tonnes: float = Field(gt=5.0, le=50.0)
    carrying_capacity_tonnes: float = Field(gt=10.0, le=100.0)
    current_terminal_id: int | None = None
    fitness_valid_until: date | None = None
    remarks: str | None = Field(default=None, max_length=400)


class WagonStatusUpdate(BaseModel):
    status: WagonStatus
    current_terminal_id: int | None = None
    remarks: str | None = Field(default=None, max_length=400)


class WagonOut(ORMModel):
    id: int
    wagon_number: str
    wagon_type: str
    tare_tonnes: float
    carrying_capacity_tonnes: float
    status: str
    current_terminal_id: int | None
    assigned_rake_id: int | None
    fitness_valid_until: date | None
    remarks: str | None
    created_at: datetime
    current_terminal: TerminalOut | None = None


class RakeCreate(BaseModel):
    rake_number: str = Field(min_length=4, max_length=40, pattern=r"^[A-Z0-9-]+$")
    traction_type: TractionType = "ELECTRIC"
    loco_number: str | None = Field(default=None, max_length=32)
    origin_terminal_id: int
    destination_terminal_id: int
    target_wagon_count: int = Field(ge=1, le=60, default=42)
    scheduled_departure: datetime | None = None
    eta: datetime | None = None


class RakeAssignWagonsRequest(BaseModel):
    wagon_ids: list[int] = Field(min_length=1, max_length=60)


class RakeStatusUpdate(BaseModel):
    status: RakeStatus
    current_terminal_id: int | None = None
    loco_number: str | None = Field(default=None, max_length=32)
    remarks: str | None = Field(default=None, max_length=400)


class RakeOut(ORMModel):
    id: int
    rake_number: str
    traction_type: str
    loco_number: str | None
    status: str
    origin_terminal_id: int
    destination_terminal_id: int
    current_terminal_id: int | None
    target_wagon_count: int
    scheduled_departure: datetime | None
    actual_departure: datetime | None
    eta: datetime | None
    actual_arrival: datetime | None
    created_at: datetime
    origin_terminal: TerminalOut | None = None
    destination_terminal: TerminalOut | None = None
    current_terminal: TerminalOut | None = None
    assigned_wagon_count: int = 0
