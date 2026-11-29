from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMModel
from app.schemas.master_data import CommodityOut, PartyOut, TerminalOut

ConsignmentStatus = Literal[
    "BOOKED",
    "ALLOTTED",
    "LOADING",
    "IN_TRANSIT",
    "ARRIVED",
    "UNLOADING",
    "DELIVERED",
    "DETAINED",
    "CANCELLED",
]

PriorityType = Literal["STANDARD", "PRIORITY", "ESSENTIAL"]

DelayReasonCode = Literal[
    "LOCO_SHORTAGE",
    "PATH_CONGESTION",
    "TIPPLER_CRANE_FAILURE",
    "WEIGHBRIDGE_DELAY",
    "WEATHER_CAUTION_ORDER",
    "DOCUMENTATION_HOLD",
    "YARD_SHUNTING_DELAY",
    "SICK_WAGON_DETACHMENT",
]

EventType = Literal[
    "BOOKING_CREATED",
    "RAKE_ALLOTTED",
    "LOADING_STARTED",
    "LOADING_COMPLETED",
    "RAKE_DISPATCHED",
    "TRANSIT_CHECKPOINT",
    "DETENTION_RECORDED",
    "RAKE_ARRIVED",
    "UNLOADING_STARTED",
    "UNLOADING_COMPLETED",
    "DELIVERY_CONFIRMED",
    "CANCELLED",
]


class ConsignmentCreate(BaseModel):
    rr_number: str | None = Field(default=None, max_length=40, pattern=r"^[A-Z0-9-]+$")
    consignor_id: int
    consignee_id: int
    origin_terminal_id: int
    destination_terminal_id: int
    commodity_id: int
    wagon_count_requested: int = Field(ge=1, le=60)
    weight_tonnes: float = Field(gt=1.0, le=5000.0)
    distance_km: float = Field(gt=5.0, le=4500.0)
    priority: PriorityType = "STANDARD"
    expected_delivery_at: datetime | None = None
    remarks: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def check_distinct_terminals(self) -> "ConsignmentCreate":
        if self.origin_terminal_id == self.destination_terminal_id:
            raise ValueError("Origin terminal and destination terminal must be different.")
        return self


class ConsignmentTransitionRequest(BaseModel):
    target_status: ConsignmentStatus
    rake_id: int | None = None
    delay_reason_code: DelayReasonCode | None = None
    delay_minutes: int = Field(ge=0, le=20000, default=0)
    location_note: str | None = Field(default=None, max_length=120)
    remarks: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_delay_fields(self) -> "ConsignmentTransitionRequest":
        if self.target_status == "DETAINED" and not self.delay_reason_code:
            raise ValueError("delay_reason_code is required when moving consignment to DETAINED.")
        if self.delay_minutes > 0 and not self.delay_reason_code:
            raise ValueError("delay_reason_code is required when delay_minutes > 0.")
        return self


class OperationalEventCreate(BaseModel):
    consignment_id: int | None = None
    rake_id: int | None = None
    terminal_id: int | None = None
    event_type: EventType
    delay_reason_code: DelayReasonCode | None = None
    delay_minutes: int = Field(ge=0, le=20000, default=0)
    location_note: str | None = Field(default=None, max_length=120)
    remarks: str | None = Field(default=None, max_length=500)


class OperationalEventOut(ORMModel):
    id: int
    consignment_id: int | None
    rake_id: int | None
    terminal_id: int | None
    event_type: str
    delay_reason_code: str | None
    delay_minutes: int
    location_note: str | None
    remarks: str | None
    recorded_by_id: int | None
    occurred_at: datetime
    terminal: TerminalOut | None = None


class DocumentMetadataOut(ORMModel):
    id: int
    consignment_id: int
    doc_type: str
    title: str
    file_name: str
    mime_type: str
    file_size_bytes: int
    sha256_checksum: str
    visibility: str
    uploaded_by_id: int | None
    uploaded_at: datetime


class ConsignmentOut(ORMModel):
    id: int
    rr_number: str
    consignor_id: int
    consignee_id: int
    origin_terminal_id: int
    destination_terminal_id: int
    commodity_id: int
    rake_id: int | None
    wagon_count_requested: int
    weight_tonnes: float
    distance_km: float
    freight_amount_inr: float | None
    commercial_fields_masked: bool = False
    priority: str
    status: str
    delay_reason_code: str | None
    total_delay_minutes: int
    booked_at: datetime
    expected_delivery_at: datetime | None
    delivered_at: datetime | None
    remarks: str | None
    is_demo_data: bool
    updated_at: datetime
    consignor: PartyOut | None = None
    consignee: PartyOut | None = None
    origin_terminal: TerminalOut | None = None
    destination_terminal: TerminalOut | None = None
    commodity: CommodityOut | None = None
    rake_number: str | None = None


class ConsignmentDetailOut(ConsignmentOut):
    allowed_next_statuses: list[str] = []
    events: list[OperationalEventOut] = []
    documents: list[DocumentMetadataOut] = []
