from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import COMMERCIAL_PRIVILEGED_ROLES, UserRole
from app.models.commodity import Commodity
from app.models.consignment import Consignment
from app.models.event import OperationalEvent
from app.models.rake import Rake
from app.models.terminal import Terminal
from app.models.user import User
from app.models.wagon import Wagon
from app.schemas.analytics import (
    AnalyticsOverviewOut,
    CommodityBreakdownItem,
    DashboardSummaryOut,
    DelayBreakdownItem,
    RouteAnalyticsItem,
)
from app.schemas.master_data import TerminalWorkloadOut

DELAY_REASON_LABELS: dict[str, str] = {
    "LOCO_SHORTAGE": "Locomotive / Crew Shortage",
    "PATH_CONGESTION": "Sectional Path Congestion",
    "TIPPLER_CRANE_FAILURE": "Tippler / Crane Equipment Issue",
    "WEIGHBRIDGE_DELAY": "In-Motion Weighbridge Queue",
    "WEATHER_CAUTION_ORDER": "Weather / Engineering Caution Order",
    "DOCUMENTATION_HOLD": "Commercial / Forwarding Doc Hold",
    "YARD_SHUNTING_DELAY": "Yard Shunting & Marshalling Delay",
    "SICK_WAGON_DETACHMENT": "Sick Wagon Detachment (TXR)",
}


def build_dashboard_summary(db: Session, user: User) -> DashboardSummaryOut:
    settings = get_settings()
    query = db.query(Consignment)
    if UserRole(user.role) == UserRole.CUSTOMER_VIEWER and user.party_id:
        query = query.filter(
            (Consignment.consignor_id == user.party_id)
            | (Consignment.consignee_id == user.party_id)
        )

    consignments = query.all()
    total = len(consignments)
    delivered = sum(1 for c in consignments if c.status == "DELIVERED")
    detained = sum(1 for c in consignments if c.status == "DETAINED")
    active = sum(1 for c in consignments if c.status not in {"DELIVERED", "CANCELLED"})
    active_tonnage = round(
        sum(c.weight_tonnes for c in consignments if c.status not in {"DELIVERED", "CANCELLED"}),
        2,
    )
    non_cancelled = [c for c in consignments if c.status != "CANCELLED"]
    on_time_count = sum(1 for c in non_cancelled if c.total_delay_minutes <= 60)
    on_time_rate = (
        round((on_time_count / len(non_cancelled)) * 100.0, 1) if non_cancelled else 100.0
    )

    rakes_in_transit = db.query(Rake).filter(Rake.status.in_(["DISPATCHED", "IN_TRANSIT"])).count()
    rakes_forming = db.query(Rake).filter(Rake.status.in_(["FORMING", "LOADED"])).count()
    wagons_available = db.query(Wagon).filter(Wagon.status == "AVAILABLE").count()
    wagons_sick = db.query(Wagon).filter(Wagon.status == "SICK_LINE").count()

    return DashboardSummaryOut(
        total_consignments=total,
        active_consignments=active,
        delivered_consignments=delivered,
        detained_consignments=detained,
        total_tonnage_active=active_tonnage,
        rakes_in_transit=rakes_in_transit,
        rakes_forming_or_loading=rakes_forming,
        wagons_available=wagons_available,
        wagons_sick_line=wagons_sick,
        on_time_rate_pct=on_time_rate,
        demo_disclaimer=(
            "SIMULATED PROTOTYPE DATA ONLY — Not connected to Indian Railways FOIS, ICMS, "
            "or live CRIS production systems."
        ),
        integration_mode=settings.INTEGRATION_MODE,
    )


def build_analytics_overview(db: Session, user: User) -> AnalyticsOverviewOut:
    role = UserRole(user.role)
    show_commercial = role in COMMERCIAL_PRIVILEGED_ROLES

    consignment_query = db.query(Consignment)
    if role == UserRole.CUSTOMER_VIEWER and user.party_id:
        consignment_query = consignment_query.filter(
            (Consignment.consignor_id == user.party_id)
            | (Consignment.consignee_id == user.party_id)
        )
    consignments = consignment_query.all()
    consignment_ids = [c.id for c in consignments]

    status_dist: dict[str, int] = defaultdict(int)
    for c in consignments:
        status_dist[c.status] += 1

    # Delay reason breakdown from operational events scoped to visible consignments
    event_query = db.query(OperationalEvent).filter(OperationalEvent.delay_reason_code.isnot(None))
    if role == UserRole.CUSTOMER_VIEWER:
        delay_events = (
            event_query.filter(OperationalEvent.consignment_id.in_(consignment_ids)).all()
            if consignment_ids
            else []
        )
    else:
        delay_events = event_query.all()

    delay_buckets: dict[str, dict[str, int]] = defaultdict(lambda: {"count": 0, "minutes": 0})
    for ev in delay_events:
        code = ev.delay_reason_code or "OTHER"
        delay_buckets[code]["count"] += 1
        delay_buckets[code]["minutes"] += ev.delay_minutes

    delay_breakdown = sorted(
        [
            DelayBreakdownItem(
                delay_reason_code=code,
                label=DELAY_REASON_LABELS.get(code, code.replace("_", " ").title()),
                event_count=vals["count"],
                total_delay_minutes=vals["minutes"],
            )
            for code, vals in delay_buckets.items()
        ],
        key=lambda x: x.total_delay_minutes,
        reverse=True,
    )

    @dataclass
    class _CommodityAcc:
        comm: Commodity
        count: int = 0
        tonnes: float = 0.0
        freight: float = 0.0

    # Commodity breakdown
    comm_buckets: dict[int, _CommodityAcc] = {}
    for c in consignments:
        if c.status == "CANCELLED" or not c.commodity:
            continue
        acc = comm_buckets.get(c.commodity_id)
        if acc is None:
            acc = _CommodityAcc(comm=c.commodity)
            comm_buckets[c.commodity_id] = acc
        acc.count += 1
        acc.tonnes += c.weight_tonnes
        acc.freight += c.freight_amount_inr

    commodity_breakdown = sorted(
        [
            CommodityBreakdownItem(
                commodity_code=b.comm.code,
                commodity_name=b.comm.name,
                category=b.comm.category,
                consignment_count=b.count,
                total_tonnes=round(b.tonnes, 2),
                total_freight_inr=round(b.freight, 2) if show_commercial else None,
            )
            for b in comm_buckets.values()
        ],
        key=lambda x: x.total_tonnes,
        reverse=True,
    )

    # Top OD routes
    route_buckets: dict[tuple[int, int], dict] = {}
    for c in consignments:
        if not c.origin_terminal or not c.destination_terminal:
            continue
        key = (c.origin_terminal_id, c.destination_terminal_id)
        rb = route_buckets.setdefault(
            key,
            {
                "origin": c.origin_terminal,
                "dest": c.destination_terminal,
                "count": 0,
                "tonnes": 0.0,
                "delay": 0,
            },
        )
        rb["count"] += 1
        rb["tonnes"] += c.weight_tonnes
        rb["delay"] += c.total_delay_minutes

    top_routes = sorted(
        [
            RouteAnalyticsItem(
                origin_code=rb["origin"].code,
                destination_code=rb["dest"].code,
                origin_name=rb["origin"].name,
                destination_name=rb["dest"].name,
                consignment_count=rb["count"],
                total_tonnes=round(rb["tonnes"], 2),
                avg_delay_minutes=round(rb["delay"] / rb["count"], 1),
            )
            for rb in route_buckets.values()
        ],
        key=lambda x: x.total_tonnes,
        reverse=True,
    )

    return AnalyticsOverviewOut(
        delay_breakdown=delay_breakdown,
        commodity_breakdown=commodity_breakdown,
        top_routes=top_routes[:10],
        status_distribution=dict(status_dist),
        commercial_values_masked=not show_commercial,
    )


def build_terminal_workloads(db: Session) -> list[TerminalWorkloadOut]:
    terminals = db.query(Terminal).order_by(Terminal.code.asc()).all()
    results: list[TerminalWorkloadOut] = []
    for t in terminals:
        active_rakes = (
            db.query(func.count(Rake.id))
            .filter(
                Rake.current_terminal_id == t.id,
                Rake.status.in_(["FORMING", "LOADED", "ARRIVED", "UNLOADED"]),
            )
            .scalar()
            or 0
        )
        avail_wagons = (
            db.query(func.count(Wagon.id))
            .filter(Wagon.current_terminal_id == t.id, Wagon.status == "AVAILABLE")
            .scalar()
            or 0
        )
        sick_wagons = (
            db.query(func.count(Wagon.id))
            .filter(Wagon.current_terminal_id == t.id, Wagon.status == "SICK_LINE")
            .scalar()
            or 0
        )
        active_consignments = (
            db.query(func.count(Consignment.id))
            .filter(
                (Consignment.origin_terminal_id == t.id)
                | (Consignment.destination_terminal_id == t.id),
                Consignment.status.notin_(["DELIVERED", "CANCELLED"]),
            )
            .scalar()
            or 0
        )
        utilization = min(round((active_rakes / max(t.capacity_rakes, 1)) * 100.0, 1), 100.0)
        results.append(
            TerminalWorkloadOut(
                id=t.id,
                code=t.code,
                name=t.name,
                terminal_type=t.terminal_type,
                zone_code=t.zone_code,
                division_code=t.division_code,
                state=t.state,
                capacity_rakes=t.capacity_rakes,
                loading_bays=t.loading_bays,
                latitude=t.latitude,
                longitude=t.longitude,
                is_synthetic=t.is_synthetic,
                created_at=t.created_at,
                active_rakes_count=active_rakes,
                available_wagons_count=avail_wagons,
                sick_wagons_count=sick_wagons,
                active_consignments_count=active_consignments,
                utilization_pct=utilization,
            )
        )
    return results
