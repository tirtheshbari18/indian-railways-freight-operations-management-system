from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    COMMERCIAL_PRIVILEGED_ROLES,
    UserRole,
    mask_contact,
    mask_gstin,
)
from app.models.consignment import Consignment
from app.models.event import OperationalEvent
from app.models.party import Party
from app.models.rake import Rake
from app.models.user import User
from app.models.wagon import Wagon
from app.schemas.consignment import (
    ConsignmentDetailOut,
    ConsignmentOut,
    ConsignmentTransitionRequest,
    DocumentMetadataOut,
    OperationalEventOut,
)
from app.schemas.master_data import PartyOut

# Strict state machine for freight consignments
ALLOWED_CONSIGNMENT_TRANSITIONS: dict[str, list[str]] = {
    "BOOKED": ["ALLOTTED", "CANCELLED"],
    "ALLOTTED": ["LOADING", "DETAINED", "CANCELLED"],
    "LOADING": ["IN_TRANSIT", "DETAINED", "CANCELLED"],
    "IN_TRANSIT": ["ARRIVED", "DETAINED"],
    "DETAINED": ["ALLOTTED", "LOADING", "IN_TRANSIT", "ARRIVED", "UNLOADING"],
    "ARRIVED": ["UNLOADING", "DETAINED"],
    "UNLOADING": ["DELIVERED", "DETAINED"],
    "DELIVERED": [],
    "CANCELLED": [],
}

STATUS_TO_EVENT_TYPE: dict[str, str] = {
    "ALLOTTED": "RAKE_ALLOTTED",
    "LOADING": "LOADING_STARTED",
    "IN_TRANSIT": "RAKE_DISPATCHED",
    "ARRIVED": "RAKE_ARRIVED",
    "UNLOADING": "UNLOADING_STARTED",
    "DELIVERED": "DELIVERY_CONFIRMED",
    "DETAINED": "DETENTION_RECORDED",
    "CANCELLED": "CANCELLED",
}

ALLOWED_RAKE_TRANSITIONS: dict[str, list[str]] = {
    "FORMING": ["LOADED"],
    "LOADED": ["DISPATCHED", "FORMING"],
    "DISPATCHED": ["IN_TRANSIT", "ARRIVED"],
    "IN_TRANSIT": ["ARRIVED"],
    "ARRIVED": ["UNLOADED"],
    "UNLOADED": ["RELEASED"],
    "RELEASED": [],
}


def can_view_commercial_data(user: User, consignment: Consignment | None = None) -> bool:
    role = UserRole(user.role)
    if role in COMMERCIAL_PRIVILEGED_ROLES:
        return True
    if role == UserRole.CUSTOMER_VIEWER and consignment is not None and user.party_id:
        return user.party_id in (consignment.consignor_id, consignment.consignee_id)
    return False


def serialize_party(party: Party, user: User) -> PartyOut:
    role = UserRole(user.role)
    allow_unmasked = role in COMMERCIAL_PRIVILEGED_ROLES or (
        role == UserRole.CUSTOMER_VIEWER and user.party_id == party.id
    )
    if allow_unmasked:
        return PartyOut.model_validate(party)
    return PartyOut(
        id=party.id,
        party_code=party.party_code,
        name=party.name,
        party_type=party.party_type,
        gstin=mask_gstin(party.gstin) or "****",
        contact_person=mask_contact(party.contact_person) or "***PROTECTED***",
        contact_email=mask_contact(party.contact_email) or "***PROTECTED***",
        contact_phone=mask_contact(party.contact_phone) or "***PROTECTED***",
        city=party.city,
        credit_tier="PROTECTED",
        is_active=party.is_active,
        is_masked=True,
        created_at=party.created_at,
    )


def serialize_consignment(consignment: Consignment, user: User) -> ConsignmentOut:
    show_commercial = can_view_commercial_data(user, consignment)
    return ConsignmentOut(
        id=consignment.id,
        rr_number=consignment.rr_number,
        consignor_id=consignment.consignor_id,
        consignee_id=consignment.consignee_id,
        origin_terminal_id=consignment.origin_terminal_id,
        destination_terminal_id=consignment.destination_terminal_id,
        commodity_id=consignment.commodity_id,
        rake_id=consignment.rake_id,
        wagon_count_requested=consignment.wagon_count_requested,
        weight_tonnes=consignment.weight_tonnes,
        distance_km=consignment.distance_km,
        freight_amount_inr=consignment.freight_amount_inr if show_commercial else None,
        commercial_fields_masked=not show_commercial,
        priority=consignment.priority,
        status=consignment.status,
        delay_reason_code=consignment.delay_reason_code,
        total_delay_minutes=consignment.total_delay_minutes,
        booked_at=consignment.booked_at,
        expected_delivery_at=consignment.expected_delivery_at,
        delivered_at=consignment.delivered_at,
        remarks=consignment.remarks,
        is_demo_data=consignment.is_demo_data,
        updated_at=consignment.updated_at,
        consignor=serialize_party(consignment.consignor, user) if consignment.consignor else None,
        consignee=serialize_party(consignment.consignee, user) if consignment.consignee else None,
        origin_terminal=consignment.origin_terminal,
        destination_terminal=consignment.destination_terminal,
        commodity=consignment.commodity,
        rake_number=consignment.rake.rake_number if consignment.rake else None,
    )


def serialize_consignment_detail(consignment: Consignment, user: User) -> ConsignmentDetailOut:
    base = serialize_consignment(consignment, user)
    role = UserRole(user.role)
    visible_docs = [
        DocumentMetadataOut.model_validate(d)
        for d in consignment.documents
        if d.visibility != "COMMERCIAL" or role in COMMERCIAL_PRIVILEGED_ROLES
    ]
    events = [OperationalEventOut.model_validate(e) for e in consignment.events]
    return ConsignmentDetailOut(
        **base.model_dump(),
        allowed_next_statuses=ALLOWED_CONSIGNMENT_TRANSITIONS.get(consignment.status, []),
        events=events,
        documents=visible_docs,
    )


def transition_consignment(
    db: Session,
    consignment: Consignment,
    payload: ConsignmentTransitionRequest,
    actor: User,
) -> OperationalEvent:
    allowed = ALLOWED_CONSIGNMENT_TRANSITIONS.get(consignment.status, [])
    if payload.target_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Invalid status transition from '{consignment.status}' to "
                f"'{payload.target_status}'. Allowed next states: {allowed}"
            ),
        )

    if payload.target_status == "ALLOTTED":
        rake_id = payload.rake_id or consignment.rake_id
        if not rake_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A rake_id must be provided when transitioning consignment to ALLOTTED.",
            )
        rake = db.get(Rake, rake_id)
        if not rake:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rake not found.")
        if rake.status == "RELEASED":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Cannot allot a RELEASED rake.",
            )
        consignment.rake_id = rake.id

    consignment.status = payload.target_status
    if payload.delay_reason_code:
        consignment.delay_reason_code = payload.delay_reason_code
    if payload.delay_minutes > 0:
        consignment.total_delay_minutes += payload.delay_minutes
    if payload.target_status == "DELIVERED":
        consignment.delivered_at = datetime.now(UTC)

    terminal_id = (
        consignment.destination_terminal_id
        if payload.target_status in {"ARRIVED", "UNLOADING", "DELIVERED"}
        else consignment.origin_terminal_id
    )
    event = OperationalEvent(
        consignment_id=consignment.id,
        rake_id=consignment.rake_id,
        terminal_id=terminal_id,
        event_type=STATUS_TO_EVENT_TYPE[payload.target_status],
        delay_reason_code=payload.delay_reason_code,
        delay_minutes=payload.delay_minutes,
        location_note=payload.location_note,
        remarks=payload.remarks or f"Transitioned to {payload.target_status}",
        recorded_by_id=actor.id,
    )
    db.add(event)
    return event


def assign_wagons_to_rake(db: Session, rake: Rake, wagon_ids: list[int]) -> list[Wagon]:
    if rake.status not in {"FORMING", "LOADED"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Cannot assign wagons while rake is in '{rake.status}' state.",
        )
    wagons = db.query(Wagon).filter(Wagon.id.in_(wagon_ids)).all()
    if len(wagons) != len(set(wagon_ids)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more requested wagon IDs were not found.",
        )

    for wagon in wagons:
        if wagon.status == "SICK_LINE":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Wagon {wagon.wagon_number} is in SICK_LINE and cannot be allotted.",
            )
        if wagon.assigned_rake_id is not None and wagon.assigned_rake_id != rake.id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Wagon {wagon.wagon_number} is already assigned to another rake.",
            )

    existing_count = len(rake.wagons)
    new_additions = sum(1 for w in wagons if w.assigned_rake_id != rake.id)
    if existing_count + new_additions > rake.target_wagon_count:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Assigning {new_additions} wagon(s) exceeds rake target composition "
                f"({rake.target_wagon_count})."
            ),
        )

    for wagon in wagons:
        wagon.assigned_rake_id = rake.id
        wagon.status = "ALLOCATED"
        wagon.current_terminal_id = rake.current_terminal_id or rake.origin_terminal_id
    return wagons
