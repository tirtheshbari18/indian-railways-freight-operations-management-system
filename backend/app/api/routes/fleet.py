from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.security import OPERATIONAL_ROLES
from app.db.session import get_db
from app.models.event import OperationalEvent
from app.models.rake import Rake
from app.models.terminal import Terminal
from app.models.user import User
from app.models.wagon import Wagon
from app.schemas.fleet import (
    RakeAssignWagonsRequest,
    RakeCreate,
    RakeOut,
    RakeStatusUpdate,
    WagonCreate,
    WagonOut,
    WagonStatusUpdate,
)
from app.services.audit_service import record_audit_log
from app.services.workflow import ALLOWED_RAKE_TRANSITIONS, assign_wagons_to_rake

router = APIRouter(tags=["Wagons & Rakes"])


def _serialize_rake(rake: Rake) -> RakeOut:
    return RakeOut(
        id=rake.id,
        rake_number=rake.rake_number,
        traction_type=rake.traction_type,
        loco_number=rake.loco_number,
        status=rake.status,
        origin_terminal_id=rake.origin_terminal_id,
        destination_terminal_id=rake.destination_terminal_id,
        current_terminal_id=rake.current_terminal_id,
        target_wagon_count=rake.target_wagon_count,
        scheduled_departure=rake.scheduled_departure,
        actual_departure=rake.actual_departure,
        eta=rake.eta,
        actual_arrival=rake.actual_arrival,
        created_at=rake.created_at,
        origin_terminal=rake.origin_terminal,
        destination_terminal=rake.destination_terminal,
        current_terminal=rake.current_terminal,
        assigned_wagon_count=len(rake.wagons),
    )


@router.get("/wagons", response_model=list[WagonOut])
def list_wagons(
    status_filter: str | None = Query(default=None, alias="status"),
    wagon_type: str | None = None,
    terminal_id: int | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[WagonOut]:
    query = db.query(Wagon).order_by(Wagon.wagon_number.asc())
    if status_filter:
        query = query.filter(Wagon.status == status_filter)
    if wagon_type:
        query = query.filter(Wagon.wagon_type == wagon_type)
    if terminal_id:
        query = query.filter(Wagon.current_terminal_id == terminal_id)
    if search:
        query = query.filter(Wagon.wagon_number.ilike(f"%{search.strip()}%"))
    return [WagonOut.model_validate(w) for w in query.all()]


@router.post("/wagons", response_model=WagonOut, status_code=status.HTTP_201_CREATED)
def create_wagon(
    payload: WagonCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> WagonOut:
    if db.query(Wagon).filter(Wagon.wagon_number == payload.wagon_number).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Wagon '{payload.wagon_number}' already exists.",
        )
    if payload.current_terminal_id and not db.get(Terminal, payload.current_terminal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Terminal not found.")
    wagon = Wagon(**payload.model_dump(), status="AVAILABLE")
    db.add(wagon)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="WAGON_CREATED",
        entity_type="WAGON",
        entity_id=wagon.wagon_number,
        summary=f"Added wagon {wagon.wagon_number} ({wagon.wagon_type})",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(wagon)
    return WagonOut.model_validate(wagon)


@router.patch("/wagons/{wagon_id}/status", response_model=WagonOut)
def update_wagon_status(
    wagon_id: int,
    payload: WagonStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> WagonOut:
    wagon = db.get(Wagon, wagon_id)
    if not wagon:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wagon not found.")
    if payload.status == "SICK_LINE" and wagon.assigned_rake_id is not None:
        # Detach from rake on sick-line marking
        wagon.assigned_rake_id = None
    wagon.status = payload.status
    if payload.current_terminal_id is not None:
        if not db.get(Terminal, payload.current_terminal_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Target terminal not found."
            )
        wagon.current_terminal_id = payload.current_terminal_id
    if payload.remarks is not None:
        wagon.remarks = payload.remarks

    record_audit_log(
        db,
        actor=current_user,
        action="WAGON_STATUS_UPDATED",
        entity_type="WAGON",
        entity_id=wagon.wagon_number,
        summary=f"Wagon {wagon.wagon_number} status -> {wagon.status}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(wagon)
    return WagonOut.model_validate(wagon)


@router.get("/rakes", response_model=list[RakeOut])
def list_rakes(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[RakeOut]:
    query = db.query(Rake).order_by(Rake.created_at.desc())
    if status_filter:
        query = query.filter(Rake.status == status_filter)
    return [_serialize_rake(r) for r in query.all()]


@router.post("/rakes", response_model=RakeOut, status_code=status.HTTP_201_CREATED)
def create_rake(
    payload: RakeCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> RakeOut:
    if payload.origin_terminal_id == payload.destination_terminal_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Origin and destination terminals must be different.",
        )
    if db.query(Rake).filter(Rake.rake_number == payload.rake_number).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Rake '{payload.rake_number}' already exists.",
        )
    if not db.get(Terminal, payload.origin_terminal_id) or not db.get(
        Terminal, payload.destination_terminal_id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Terminal not found.")

    rake = Rake(
        rake_number=payload.rake_number,
        traction_type=payload.traction_type,
        loco_number=payload.loco_number,
        status="FORMING",
        origin_terminal_id=payload.origin_terminal_id,
        destination_terminal_id=payload.destination_terminal_id,
        current_terminal_id=payload.origin_terminal_id,
        target_wagon_count=payload.target_wagon_count,
        scheduled_departure=payload.scheduled_departure,
        eta=payload.eta,
    )
    db.add(rake)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="RAKE_CREATED",
        entity_type="RAKE",
        entity_id=rake.rake_number,
        summary=f"Formed rake {rake.rake_number} ({rake.traction_type})",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(rake)
    return _serialize_rake(rake)


@router.post("/rakes/{rake_id}/assign-wagons", response_model=RakeOut)
def assign_wagons(
    rake_id: int,
    payload: RakeAssignWagonsRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> RakeOut:
    rake = db.get(Rake, rake_id)
    if not rake:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rake not found.")
    assigned = assign_wagons_to_rake(db, rake, payload.wagon_ids)
    record_audit_log(
        db,
        actor=current_user,
        action="RAKE_WAGONS_ASSIGNED",
        entity_type="RAKE",
        entity_id=rake.rake_number,
        summary=f"Assigned {len(assigned)} wagon(s) to rake {rake.rake_number}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(rake)
    return _serialize_rake(rake)


@router.patch("/rakes/{rake_id}/status", response_model=RakeOut)
def update_rake_status(
    rake_id: int,
    payload: RakeStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> RakeOut:
    rake = db.get(Rake, rake_id)
    if not rake:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rake not found.")

    allowed = ALLOWED_RAKE_TRANSITIONS.get(rake.status, [])
    if payload.status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Invalid rake transition '{rake.status}' -> '{payload.status}'. Allowed: {allowed}"
            ),
        )

    rake.status = payload.status
    if payload.loco_number:
        rake.loco_number = payload.loco_number
    if payload.current_terminal_id:
        rake.current_terminal_id = payload.current_terminal_id

    now = datetime.now(UTC)
    if payload.status == "DISPATCHED":
        rake.actual_departure = now
        for w in rake.wagons:
            w.status = "IN_TRANSIT"
    elif payload.status == "ARRIVED":
        rake.actual_arrival = now
        rake.current_terminal_id = rake.destination_terminal_id
        for w in rake.wagons:
            w.status = "UNLOADING"
            w.current_terminal_id = rake.destination_terminal_id
    elif payload.status == "RELEASED":
        for w in rake.wagons:
            w.status = "AVAILABLE"
            w.assigned_rake_id = None
            w.current_terminal_id = rake.current_terminal_id or rake.destination_terminal_id

    db.add(
        OperationalEvent(
            rake_id=rake.id,
            terminal_id=rake.current_terminal_id,
            event_type="RAKE_DISPATCHED"
            if payload.status == "DISPATCHED"
            else ("RAKE_ARRIVED" if payload.status == "ARRIVED" else "TRANSIT_CHECKPOINT"),
            remarks=payload.remarks or f"Rake {rake.rake_number} moved to {payload.status}",
            recorded_by_id=current_user.id,
        )
    )
    record_audit_log(
        db,
        actor=current_user,
        action="RAKE_STATUS_UPDATED",
        entity_type="RAKE",
        entity_id=rake.rake_number,
        summary=f"Rake {rake.rake_number} status -> {rake.status}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(rake)
    return _serialize_rake(rake)
