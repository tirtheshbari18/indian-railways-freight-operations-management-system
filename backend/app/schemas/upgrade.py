from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel
from app.schemas.master_data import CommodityOut, TerminalOut


class LocomotiveClassCreate(BaseModel):
    class_code: str = Field(min_length=2, max_length=32)
    family_name: str = Field(min_length=2, max_length=80)
    nickname: str | None = None
    service_category: Literal[
        "ACTIVE_FREIGHT", "LEGACY_ACTIVE", "LEGACY_RETIRED", "MIXED_DUTY", "SHUNTING"
    ]
    traction_type: Literal["ELECTRIC", "DIESEL"]
    manufacturer: str = Field(min_length=2, max_length=120)
    horsepower: int = Field(ge=200, le=20000)
    max_speed_kmph: int = Field(ge=25, le=200)
    starting_tractive_effort_kn: float = Field(gt=10.0, le=1500.0)
    continuous_tractive_effort_kn: float = Field(gt=10.0, le=1200.0)
    axle_load_tonnes: float = Field(gt=8.0, le=35.0)
    total_weight_tonnes: float = Field(gt=20.0, le=350.0)
    traction_motors: int = Field(ge=0, le=16)
    wheel_arrangement: str = Field(min_length=2, max_length=32)
    brake_system: str = Field(min_length=2, max_length=80)
    default_livery: str = Field(min_length=2, max_length=100)
    dfc_compatible: bool = False
    permitted_corridors: str = "CONVENTIONAL"
    signalling_compatibility: str = "ABS / Conventional"
    operating_restrictions: str | None = None
    is_retired_class: bool = False
    data_provenance: str = "Administrator Entry (Demo)"


class LocomotiveClassOut(ORMModel):
    id: int
    class_code: str
    family_name: str
    nickname: str | None
    service_category: str
    traction_type: str
    manufacturer: str
    horsepower: int
    max_speed_kmph: int
    starting_tractive_effort_kn: float
    continuous_tractive_effort_kn: float
    axle_load_tonnes: float
    total_weight_tonnes: float
    traction_motors: int
    wheel_arrangement: str
    gauge: str
    brake_system: str
    default_livery: str
    dfc_compatible: bool
    permitted_corridors: str
    signalling_compatibility: str
    operating_restrictions: str | None
    is_retired_class: bool
    data_provenance: str


class LocomotiveMaintenanceOut(ORMModel):
    id: int
    locomotive_id: int
    schedule_type: str
    shed_code: str
    summary: str
    cleared_for_service: bool
    performed_at: datetime


class LocomotiveCreate(BaseModel):
    loco_number: str = Field(min_length=3, max_length=32)
    class_id: int
    railway_zone: str = Field(min_length=2, max_length=16)
    loco_shed: str = Field(min_length=2, max_length=40)
    status: Literal["OPERATIONAL", "UNDER_MAINTENANCE", "RETIRED", "PRESERVED", "ALLOCATED"] = (
        "OPERATIONAL"
    )
    current_terminal_id: int | None = None
    dfc_authorized: bool = False
    livery: str | None = None
    remarks: str | None = None


class LocomotiveUpdate(BaseModel):
    status: (
        Literal["OPERATIONAL", "UNDER_MAINTENANCE", "RETIRED", "PRESERVED", "ALLOCATED"] | None
    ) = None
    railway_zone: str | None = None
    loco_shed: str | None = None
    dfc_authorized: bool | None = None
    current_terminal_id: int | None = None
    remarks: str | None = None


class LocomotiveOut(ORMModel):
    id: int
    loco_number: str
    class_id: int
    railway_zone: str
    loco_shed: str
    status: str
    current_terminal_id: int | None
    dfc_authorized: bool
    livery: str
    last_poh_date: date | None
    next_schedule_date: date | None
    remarks: str | None
    loco_class: LocomotiveClassOut
    current_terminal: TerminalOut | None = None
    maintenance_logs: list[LocomotiveMaintenanceOut] = []


class WagonTypeCreate(BaseModel):
    type_code: str = Field(min_length=2, max_length=32)
    full_name: str = Field(min_length=3, max_length=180)
    category: Literal["OPEN", "COVERED", "HOPPER", "FLAT", "TANK", "SPECIAL"]
    tare_tonnes: float = Field(gt=5.0, le=80.0)
    permissible_payload_tonnes: float = Field(ge=0.0, le=120.0)
    axle_load_tonnes: float = Field(gt=4.0, le=32.0)
    length_mm: int = Field(ge=5000, le=30000)
    width_mm: int = Field(ge=2000, le=4000)
    height_mm: int = Field(ge=800, le=5000)
    bogie_type: str = "CASNUB 22HS"
    coupler_type: str = "CBC"
    brake_system: str = "Twin Pipe Air Brake"
    loading_unloading_mechanism: str = "Standard"
    compatible_commodities: str
    dfc_compatible: bool = True
    max_speed_kmph: int = Field(ge=30, le=130, default=100)
    hazmat_class: str | None = None
    spec_provenance: str = "Administrator Entry (Demo)"


class WagonTypeOut(ORMModel):
    id: int
    type_code: str
    full_name: str
    category: str
    tare_tonnes: float
    permissible_payload_tonnes: float
    gross_weight_tonnes: float
    axle_load_tonnes: float
    length_mm: int
    width_mm: int
    height_mm: int
    num_axles: int
    bogie_type: str
    coupler_type: str
    brake_system: str
    loading_unloading_mechanism: str
    compatible_commodities: str
    ownership_type: str
    route_compatibility: str
    dfc_compatible: bool
    max_speed_kmph: int
    hazmat_class: str | None
    spec_provenance: str


class DfcCorridorOut(ORMModel):
    id: int
    code: str
    name: str
    total_length_km: float
    status: str
    traction_system: str
    max_axle_load_tonnes: float
    signalling_system: str
    funding_partner: str | None
    is_operational: bool
    description: str | None


class DfcStationCreate(BaseModel):
    corridor_id: int
    station_code: str = Field(min_length=2, max_length=24)
    station_name: str = Field(min_length=2, max_length=140)
    chainage_km: float = Field(ge=0.0, le=3000.0)
    station_type: Literal[
        "TERMINAL",
        "DFC_JUNCTION",
        "IR_INTERCHANGE",
        "CROSSING_STATION",
        "IMD_TERMINAL",
        "PORT_LINK",
        "DEPOT",
    ]
    section_status: Literal["OPERATIONAL", "UNDER_CONSTRUCTION", "PROPOSED"] = "OPERATIONAL"
    loop_lines_count: int = Field(ge=1, le=20, default=4)
    max_train_length_m: int = Field(ge=300, le=2500, default=1500)
    has_ohe_substation: bool = False
    has_maintenance_depot: bool = False
    ir_interchange_code: str | None = None
    state: str = Field(min_length=2, max_length=64)
    latitude: float = Field(ge=6.0, le=38.0)
    longitude: float = Field(ge=68.0, le=98.0)


class DfcStationOut(ORMModel):
    id: int
    corridor_id: int
    station_code: str
    station_name: str
    chainage_km: float
    station_type: str
    section_status: str
    loop_lines_count: int
    max_train_length_m: int
    has_ohe_substation: bool
    has_maintenance_depot: bool
    ir_interchange_code: str | None
    state: str
    latitude: float
    longitude: float
    yard_layout_notes: str | None


class TrackSectionOut(ORMModel):
    id: int
    corridor_id: int
    from_station_id: int
    to_station_id: int
    section_name: str
    distance_km: float
    section_status: str
    max_speed_kmph: int
    max_axle_load_tonnes: float
    max_train_length_m: int
    track_config: str
    signalling: str
    current_occupancy_trains: int
    congestion_level: str
    speed_restriction_kmph: int | None
    from_station: DfcStationOut | None = None
    to_station: DfcStationOut | None = None


class FormationWagonSpec(BaseModel):
    wagon_type_code: str
    cargo_tonnes: float = Field(ge=0.0, le=120.0)
    wagon_number_label: str | None = None
    brake_operative: bool = True


class FormationValidateRequest(BaseModel):
    lead_locomotive_id: int
    banking_locomotive_id: int | None = None
    multi_unit_mode: Literal["SINGLE", "DOUBLE_HEADED", "BANKED", "MU"] = "SINGLE"
    corridor_id: int
    origin_station_id: int
    destination_station_id: int
    commodity_id: int
    wagons: list[FormationWagonSpec] = Field(min_length=1, max_length=120)
    ruling_gradient_pct: float = Field(ge=0.0, le=2.5, default=0.6)


class FormationValidationResult(BaseModel):
    is_valid: bool
    errors: list[str]
    warnings: list[str]
    wagon_count: int
    total_length_m: float
    total_tare_tonnes: float
    total_cargo_tonnes: float
    gross_weight_tonnes: float
    max_wagon_axle_load_tonnes: float
    loco_axle_load_tonnes: float
    required_hp: int
    available_hp: int
    brake_continuity_pct: float
    max_permissible_speed_kmph: int
    estimated_distance_km: float


class FreightTrainCreate(BaseModel):
    train_number: str | None = None
    train_name: str = Field(min_length=3, max_length=140)
    commodity_id: int
    corridor_id: int
    origin_station_id: int
    destination_station_id: int
    lead_locomotive_id: int
    banking_locomotive_id: int | None = None
    multi_unit_mode: Literal["SINGLE", "DOUBLE_HEADED", "BANKED", "MU"] = "SINGLE"
    rake_preset_code: str | None = None
    wagons: list[FormationWagonSpec] = Field(min_length=1, max_length=120)
    direction: Literal["UP", "DOWN"] = "UP"
    scheduled_departure: datetime | None = None
    loading_terminal_code: str | None = None
    unloading_terminal_code: str | None = None
    interchange_handover_note: str | None = None


class TrainDispatchAction(BaseModel):
    action: Literal[
        "START_LOADING",
        "MARK_READY",
        "DEPART",
        "ADVANCE_SECTION",
        "LOOP_ENTRY",
        "CROSSING_HOLD",
        "OVERTAKE",
        "DETAIN",
        "ARRIVE",
        "UNLOAD",
        "COMPLETE",
        "CANCEL",
        "INTERCHANGE_HANDOVER",
    ]
    station_id: int | None = None
    speed_kmph: float = Field(ge=0.0, le=130.0, default=65.0)
    delay_minutes: int = Field(ge=0, le=2000, default=0)
    notes: str | None = None


class TrainFormationItemOut(ORMModel):
    id: int
    position: int
    wagon_number_label: str
    wagon_type_code: str
    tare_tonnes: float
    cargo_tonnes: float
    length_m: float
    brake_operative: bool


class TrainMovementOut(ORMModel):
    id: int
    station_id: int | None
    movement_type: str
    speed_kmph: float
    delay_minutes: int
    notes: str | None
    occurred_at: datetime
    station: DfcStationOut | None = None


class FreightTrainOut(ORMModel):
    id: int
    train_number: str
    train_name: str
    freight_category: str
    commodity_id: int
    corridor_id: int
    origin_station_id: int
    destination_station_id: int
    current_station_id: int | None
    next_station_id: int | None
    lead_locomotive_id: int | None
    banking_locomotive_id: int | None
    multi_unit_mode: str
    rake_preset_code: str | None
    wagon_type_code: str
    wagon_count: int
    total_length_m: float
    total_tare_tonnes: float
    total_cargo_tonnes: float
    gross_weight_tonnes: float
    calculated_axle_load_tonnes: float
    required_hp: int
    available_hp: int
    brake_continuity_pct: float
    status: str
    current_speed_kmph: float
    direction: str
    distance_travelled_km: float
    total_distance_km: float
    scheduled_departure: datetime | None
    actual_departure: datetime | None
    eta: datetime | None
    delay_minutes: int
    loading_terminal_code: str | None
    unloading_terminal_code: str | None
    scheduled_route_note: str | None
    actual_route_note: str | None
    interchange_handover_note: str | None
    validation_warnings_json: str | None
    is_simulation: bool
    commodity: CommodityOut | None = None
    corridor: DfcCorridorOut | None = None
    origin_station: DfcStationOut | None = None
    destination_station: DfcStationOut | None = None
    current_station: DfcStationOut | None = None
    next_station: DfcStationOut | None = None
    lead_locomotive: LocomotiveOut | None = None
    banking_locomotive: LocomotiveOut | None = None
    formation_items: list[TrainFormationItemOut] = []
    movements: list[TrainMovementOut] = []


class RakePresetOut(BaseModel):
    code: str
    name: str
    wagon_type_code: str
    wagon_count: int
    default_cargo_per_wagon_tonnes: float
    recommended_commodity_code: str
    recommended_loco_class: str
    description: str
