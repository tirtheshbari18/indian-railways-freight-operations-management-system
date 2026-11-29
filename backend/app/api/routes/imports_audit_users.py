import json

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.security import BOOKING_ROLES, OPERATIONAL_ROLES, UserRole, hash_password
from app.db.session import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.analytics import ImportResultOut
from app.schemas.auth import UserCreate, UserOut, UserUpdate
from app.schemas.common import AuditLogOut
from app.services.audit_service import record_audit_log
from app.services.import_service import import_consignments_csv, import_wagons_json

router = APIRouter(tags=["Imports, Audit Logs & Admin"])

SAMPLE_CONSIGNMENTS_CSV = (
    "rr_number,consignor_code,consignee_code,origin_terminal_code,destination_terminal_code,"
    "commodity_code,wagon_count_requested,weight_tonnes,distance_km,priority,remarks\n"
    "RR-DEMO-99001,PTY-DEMO-01,PTY-DEMO-02,BSP-SDG,DDU-GS,COAL-THM,42,2560,685,ESSENTIAL,"
    "Sample CSV thermal coal rake booking (Demo)\n"
    "RR-DEMO-99002,PTY-DEMO-03,PTY-DEMO-04,NGP-GS,TKD-ICD,CEM-BAG,40,2320,1095,STANDARD,"
    "Sample CSV bagged cement movement (Demo)\n"
)

SAMPLE_WAGONS_JSON = [
    {
        "wagon_number": "DEMO-BOXN-7701",
        "wagon_type": "BOXN",
        "tare_tonnes": 22.4,
        "carrying_capacity_tonnes": 61.6,
        "status": "AVAILABLE",
        "current_terminal_code": "BSP-SDG",
        "fitness_valid_until": "2027-06-30",
        "remarks": "Sample JSON import wagon 1 (Demo)",
    },
    {
        "wagon_number": "DEMO-BCNA-7702",
        "wagon_type": "BCNA",
        "tare_tonnes": 23.6,
        "carrying_capacity_tonnes": 59.0,
        "status": "AVAILABLE",
        "current_terminal_code": "NGP-GS",
        "fitness_valid_until": "2027-08-15",
        "remarks": "Sample JSON import wagon 2 (Demo)",
    },
]


@router.get("/imports/templates/consignments.csv")
def download_consignments_template() -> Response:
    return Response(
        content=SAMPLE_CONSIGNMENTS_CSV,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="consignments_import_template.csv"'},
    )


@router.get("/imports/templates/wagons.json")
def download_wagons_template() -> Response:
    return Response(
        content=json.dumps(SAMPLE_WAGONS_JSON, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="wagons_import_template.json"'},
    )


@router.post("/imports/consignments-csv", response_model=ImportResultOut)
async def upload_consignments_csv(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*BOOKING_ROLES)),
) -> ImportResultOut:
    raw = await file.read()
    result = import_consignments_csv(db, raw, current_user)
    record_audit_log(
        db,
        actor=current_user,
        action="BULK_IMPORT_CONSIGNMENTS",
        entity_type="IMPORT",
        entity_id=file.filename or "consignments.csv",
        summary=f"CSV import: {result.imported_count} created, {result.skipped_count} skipped",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return result


@router.post("/imports/wagons-json", response_model=ImportResultOut)
async def upload_wagons_json(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> ImportResultOut:
    raw = await file.read()
    result = import_wagons_json(db, raw)
    record_audit_log(
        db,
        actor=current_user,
        action="BULK_IMPORT_WAGONS",
        entity_type="IMPORT",
        entity_id=file.filename or "wagons.json",
        summary=(
            f"JSON wagon import: {result.imported_count} created, {result.skipped_count} skipped"
        ),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return result


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    action: str | None = None,
    actor_username: str | None = None,
    entity_type: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.AUDITOR)),
) -> list[AuditLogOut]:
    query = db.query(AuditLog).order_by(AuditLog.created_at.desc())
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
    if actor_username:
        query = query.filter(AuditLog.actor_username.ilike(f"%{actor_username.strip()}%"))
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    return [AuditLogOut.model_validate(a) for a in query.limit(limit).all()]


@router.get("/admin/users", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[UserOut]:
    users = db.query(User).order_by(User.id.asc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.post("/admin/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserOut:
    if (
        db.query(User)
        .filter((User.username == payload.username) | (User.email == payload.email))
        .first()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email already exists.",
        )
    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        role=payload.role.value,
        hashed_password=hash_password(payload.password),
        party_id=payload.party_id,
        assigned_terminal_id=payload.assigned_terminal_id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="USER_CREATED",
        entity_type="USER",
        entity_id=user.username,
        summary=f"Created user {user.username} with role {user.role}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.patch("/admin/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserOut:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role is not None:
        user.role = payload.role.value
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.party_id is not None:
        user.party_id = payload.party_id
    if payload.assigned_terminal_id is not None:
        user.assigned_terminal_id = payload.assigned_terminal_id

    record_audit_log(
        db,
        actor=current_user,
        action="USER_UPDATED",
        entity_type="USER",
        entity_id=user.username,
        summary=f"Updated user {user.username} (role={user.role}, active={user.is_active})",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)
