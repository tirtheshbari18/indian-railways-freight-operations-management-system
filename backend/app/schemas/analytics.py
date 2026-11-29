from pydantic import BaseModel


class DashboardSummaryOut(BaseModel):
    total_consignments: int
    active_consignments: int
    delivered_consignments: int
    detained_consignments: int
    total_tonnage_active: float
    rakes_in_transit: int
    rakes_forming_or_loading: int
    wagons_available: int
    wagons_sick_line: int
    on_time_rate_pct: float
    demo_disclaimer: str
    integration_mode: str


class DelayBreakdownItem(BaseModel):
    delay_reason_code: str
    label: str
    event_count: int
    total_delay_minutes: int


class CommodityBreakdownItem(BaseModel):
    commodity_code: str
    commodity_name: str
    category: str
    consignment_count: int
    total_tonnes: float
    total_freight_inr: float | None


class RouteAnalyticsItem(BaseModel):
    origin_code: str
    destination_code: str
    origin_name: str
    destination_name: str
    consignment_count: int
    total_tonnes: float
    avg_delay_minutes: float


class AnalyticsOverviewOut(BaseModel):
    delay_breakdown: list[DelayBreakdownItem]
    commodity_breakdown: list[CommodityBreakdownItem]
    top_routes: list[RouteAnalyticsItem]
    status_distribution: dict[str, int]
    commercial_values_masked: bool


class ImportRowError(BaseModel):
    row_number: int
    identifier: str
    error: str


class ImportResultOut(BaseModel):
    imported_count: int
    skipped_count: int
    errors: list[ImportRowError]
    created_ids: list[str]
