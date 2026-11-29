from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.adapters.fois_adapter import ExternalRakeSnapshot, get_telemetry_gateway
from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.event import OperationalEvent
from app.models.rake import Rake
from app.models.user import User
from app.schemas.analytics import AnalyticsOverviewOut, DashboardSummaryOut
from app.schemas.consignment import OperationalEventOut
from app.services.analytics import build_analytics_overview, build_dashboard_summary

router = APIRouter(tags=["Dashboard & Analytics"])


@router.get("/dashboard/summary", response_model=DashboardSummaryOut)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardSummaryOut:
    return build_dashboard_summary(db, current_user)


@router.get("/dashboard/recent-events", response_model=list[OperationalEventOut])
def get_recent_events(
    limit: int = 12,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[OperationalEventOut]:
    query = db.query(OperationalEvent).order_by(OperationalEvent.occurred_at.desc())
    if current_user.role == "CUSTOMER_VIEWER" and current_user.party_id:
        from app.models.consignment import Consignment

        party_c_ids = [
            c.id
            for c in db.query(Consignment.id)
            .filter(
                (Consignment.consignor_id == current_user.party_id)
                | (Consignment.consignee_id == current_user.party_id)
            )
            .all()
        ]
        if not party_c_ids:
            return []
        query = query.filter(OperationalEvent.consignment_id.in_(party_c_ids))
    events = query.limit(min(max(limit, 1), 50)).all()
    return [OperationalEventOut.model_validate(e) for e in events]


@router.get("/analytics/overview", response_model=AnalyticsOverviewOut)
def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyticsOverviewOut:
    return build_analytics_overview(db, current_user)


@router.get("/telemetry/mock-rake/{rake_number}", response_model=ExternalRakeSnapshot)
def get_mock_rake_telemetry(
    rake_number: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ExternalRakeSnapshot:
    settings = get_settings()
    rake = db.query(Rake).filter(Rake.rake_number == rake_number).first()
    fallback_code = rake.current_terminal.code if rake and rake.current_terminal else "DEMO-YD"
    gateway = get_telemetry_gateway(settings.INTEGRATION_MODE)
    return gateway.fetch_rake_snapshot(rake_number=rake_number, fallback_terminal=fallback_code)
