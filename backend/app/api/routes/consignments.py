import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.security import BOOKING_ROLES, OPERATIONAL_ROLES, UserRole
from app.db.session import get_db
from app.models.commodity import Commodity
from app.models.consignment import Consignment
from app.models.event import OperationalEvent
from app.models.party import Party
from app.models.terminal import Terminal
from app.models.user import User
from app.schemas.consignment import (
    ConsignmentCreate,
    ConsignmentDetailOut,
    ConsignmentOut,
    ConsignmentTransitionRequest,
    OperationalEventCreate,
    OperationalEventOut,
)
from app.services.audit_service import record_audit_log
from app.services.workflow import (
    serialize_consignment,
    serialize_consignment_detail,
    transition_consignment,
)

router = APIRouter(tags=["Consignments & Events"])


def _check_customer_scope(consignment: Consignment, user: User) -> None:
    if UserRole(user.role) == UserRole.CUSTOMER_VIEWER:
        if not user.party_id or user.party_id not in (
            consignment.consignor_id,
            consignment.consignee_id,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: consignment does not belong to your linked party.",
            )


@router.get("/consignments", response_model=list[ConsignmentOut])
def list_consignments(
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    origin_terminal_id: int | None = None,
    destination_terminal_id: int | None = None,
    commodity_id: int | None = None,
    priority: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ConsignmentOut]:
    query = db.query(Consignment).order_by(Consignment.booked_at.desc())

    if UserRole(current_user.role) == UserRole.CUSTOMER_VIEWER:
        if not current_user.party_id:
            return []
        query = query.filter(
            (Consignment.consignor_id == current_user.party_id)
            | (Consignment.consignee_id == current_user.party_id)
        )

    if status_filter:
        query = query.filter(Consignment.status == status_filter)
    if origin_terminal_id:
        query = query.filter(Consignment.origin_terminal_id == origin_terminal_id)
    if destination_terminal_id:
        query = query.filter(Consignment.destination_terminal_id == destination_terminal_id)
    if commodity_id:
        query = query.filter(Consignment.commodity_id == commodity_id)
    if priority:
        query = query.filter(Consignment.priority == priority)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Consignment.rr_number.ilike(term),
                Consignment.remarks.ilike(term),
            )
        )

    return [serialize_consignment(c, current_user) for c in query.all()]


@router.post(
    "/consignments",
    response_model=ConsignmentDetailOut,
    status_code=status.HTTP_201_CREATED,
)
def create_consignment(
    payload: ConsignmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*BOOKING_ROLES)),
) -> ConsignmentDetailOut:
    consignor = db.get(Party, payload.consignor_id)
    consignee = db.get(Party, payload.consignee_id)
    origin = db.get(Terminal, payload.origin_terminal_id)
    dest = db.get(Terminal, payload.destination_terminal_id)
    commodity = db.get(Commodity, payload.commodity_id)

    if not consignor or not consignee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Party not found.")
    if not origin or not dest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Terminal not found.")
    if not commodity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commodity not found.")

    rr_number = (
        payload.rr_number
        or f"RR-DEMO-{datetime.now(UTC).strftime('%y%m')}-{secrets.randbelow(9000) + 1000}"
    )
    if db.query(Consignment).filter(Consignment.rr_number == rr_number).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"RR number '{rr_number}' already exists.",
        )

    freight_inr = round(
        payload.weight_tonnes * payload.distance_km * commodity.standard_rate_per_tonne_km, 2
    )
    eta = payload.expected_delivery_at or (
        datetime.now(UTC) + timedelta(hours=max(12, int(payload.distance_km / 35)))
    )

    consignment = Consignment(
        rr_number=rr_number,
        consignor_id=consignor.id,
        consignee_id=consignee.id,
        origin_terminal_id=origin.id,
        destination_terminal_id=dest.id,
        commodity_id=commodity.id,
        wagon_count_requested=payload.wagon_count_requested,
        weight_tonnes=payload.weight_tonnes,
        distance_km=payload.distance_km,
        freight_amount_inr=freight_inr,
        priority=payload.priority,
        status="BOOKED",
        expected_delivery_at=eta,
        remarks=payload.remarks,
        is_demo_data=True,
        created_by_id=current_user.id,
    )
    db.add(consignment)
    db.flush()

    db.add(
        OperationalEvent(
            consignment_id=consignment.id,
            terminal_id=origin.id,
            event_type="BOOKING_CREATED",
            remarks=f"Freight booking {consignment.rr_number} created",
            recorded_by_id=current_user.id,
        )
    )
    record_audit_log(
        db,
        actor=current_user,
        action="CONSIGNMENT_BOOKED",
        entity_type="CONSIGNMENT",
        entity_id=consignment.rr_number,
        summary=(
            f"Booked {consignment.rr_number} "
            f"({origin.code} -> {dest.code}, {payload.weight_tonnes}t)"
        ),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(consignment)
    return serialize_consignment_detail(consignment, current_user)


@router.get("/consignments/{consignment_id}", response_model=ConsignmentDetailOut)
def get_consignment(
    consignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ConsignmentDetailOut:
    consignment = db.get(Consignment, consignment_id)
    if not consignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consignment not found.")
    _check_customer_scope(consignment, current_user)
    return serialize_consignment_detail(consignment, current_user)


@router.post("/consignments/{consignment_id}/transition", response_model=ConsignmentDetailOut)
def post_consignment_transition(
    consignment_id: int,
    payload: ConsignmentTransitionRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*(OPERATIONAL_ROLES | {UserRole.COMMERCIAL_CLERK}))),
) -> ConsignmentDetailOut:
    consignment = db.get(Consignment, consignment_id)
    if not consignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consignment not found.")

    if payload.target_status == "CANCELLED" and UserRole(current_user.role) == UserRole.YARD_MASTER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Yard Masters cannot cancel commercial bookings.",
        )

    prev_status = consignment.status
    transition_consignment(db, consignment, payload, current_user)
    record_audit_log(
        db,
        actor=current_user,
        action="CONSIGNMENT_TRANSITION",
        entity_type="CONSIGNMENT",
        entity_id=consignment.rr_number,
        summary=f"{consignment.rr_number}: {prev_status} -> {consignment.status}",
        details={
            "from": prev_status,
            "to": consignment.status,
            "delay_reason": payload.delay_reason_code,
            "delay_minutes": payload.delay_minutes,
        },
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(consignment)
    return serialize_consignment_detail(consignment, current_user)


@router.post(
    "/events",
    response_model=OperationalEventOut,
    status_code=status.HTTP_201_CREATED,
)
def create_operational_event(
    payload: OperationalEventCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> OperationalEventOut:
    consignment = None
    if payload.consignment_id:
        consignment = db.get(Consignment, payload.consignment_id)
        if not consignment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Consignment not found."
            )
        if payload.delay_minutes > 0:
            consignment.total_delay_minutes += payload.delay_minutes
        if payload.delay_reason_code:
            consignment.delay_reason_code = payload.delay_reason_code

    event = OperationalEvent(
        consignment_id=payload.consignment_id,
        rake_id=payload.rake_id,
        terminal_id=payload.terminal_id,
        event_type=payload.event_type,
        delay_reason_code=payload.delay_reason_code,
        delay_minutes=payload.delay_minutes,
        location_note=payload.location_note,
        remarks=payload.remarks,
        recorded_by_id=current_user.id,
    )
    db.add(event)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="EVENT_RECORDED",
        entity_type="EVENT",
        entity_id=str(event.id),
        summary=f"Recorded {event.event_type} (delay {event.delay_minutes}m)",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(event)
    return OperationalEventOut.model_validate(event)
