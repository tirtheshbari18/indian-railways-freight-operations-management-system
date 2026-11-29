from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.security import UserRole
from app.db.session import get_db
from app.models.commodity import Commodity
from app.models.party import Party
from app.models.terminal import Terminal
from app.models.user import User
from app.schemas.master_data import (
    CommodityOut,
    PartyCreate,
    PartyOut,
    TerminalCreate,
    TerminalOut,
    TerminalWorkloadOut,
)
from app.services.analytics import build_terminal_workloads
from app.services.audit_service import record_audit_log
from app.services.workflow import serialize_party

router = APIRouter(tags=["Master Data & Terminals"])


@router.get("/terminals", response_model=list[TerminalWorkloadOut])
def list_terminals(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[TerminalWorkloadOut]:
    return build_terminal_workloads(db)


@router.post("/terminals", response_model=TerminalOut, status_code=status.HTTP_201_CREATED)
def create_terminal(
    payload: TerminalCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.OPERATIONS_CONTROLLER)),
) -> TerminalOut:
    if db.query(Terminal).filter(Terminal.code == payload.code).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Terminal code '{payload.code}' already exists.",
        )
    terminal = Terminal(**payload.model_dump(), is_synthetic=True)
    db.add(terminal)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="TERMINAL_CREATED",
        entity_type="TERMINAL",
        entity_id=terminal.code,
        summary=f"Created terminal {terminal.code} ({terminal.name})",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(terminal)
    return TerminalOut.model_validate(terminal)


@router.get("/parties", response_model=list[PartyOut])
def list_parties(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PartyOut]:
    query = db.query(Party).order_by(Party.name.asc())
    if current_user.role == UserRole.CUSTOMER_VIEWER.value and current_user.party_id:
        query = query.filter(Party.id == current_user.party_id)
    return [serialize_party(p, current_user) for p in query.all()]


@router.post("/parties", response_model=PartyOut, status_code=status.HTTP_201_CREATED)
def create_party(
    payload: PartyCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.COMMERCIAL_CLERK)),
) -> PartyOut:
    if db.query(Party).filter(Party.party_code == payload.party_code).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Party code '{payload.party_code}' already exists.",
        )
    party = Party(**payload.model_dump())
    db.add(party)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="PARTY_CREATED",
        entity_type="PARTY",
        entity_id=party.party_code,
        summary=f"Registered commercial party {party.name}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(party)
    return serialize_party(party, current_user)


@router.get("/commodities", response_model=list[CommodityOut])
def list_commodities(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[CommodityOut]:
    items = db.query(Commodity).order_by(Commodity.name.asc()).all()
    return [CommodityOut.model_validate(c) for c in items]
