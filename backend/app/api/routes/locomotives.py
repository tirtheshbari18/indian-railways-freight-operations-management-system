import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.security import OPERATIONAL_ROLES, UserRole
from app.db.session import get_db
from app.models.locomotive import Locomotive, LocomotiveClass, LocomotiveMaintenanceLog
from app.models.terminal import Terminal
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.upgrade import (
    LocomotiveClassCreate,
    LocomotiveClassOut,
    LocomotiveCreate,
    LocomotiveMaintenanceOut,
    LocomotiveOut,
    LocomotiveUpdate,
)
from app.services.audit_service import record_audit_log

router = APIRouter(tags=["Locomotives"])


@router.get("/locomotive-classes", response_model=list[LocomotiveClassOut])
def list_locomotive_classes(
    traction_type: str | None = None,
    service_category: str | None = None,
    dfc_only: bool = False,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[LocomotiveClassOut]:
    query = db.query(LocomotiveClass).order_by(
        LocomotiveClass.is_retired_class.asc(),
        LocomotiveClass.horsepower.desc(),
    )
    if traction_type:
        query = query.filter(LocomotiveClass.traction_type == traction_type)
    if service_category:
        query = query.filter(LocomotiveClass.service_category == service_category)
    if dfc_only:
        query = query.filter(LocomotiveClass.dfc_compatible.is_(True))
    return [LocomotiveClassOut.model_validate(c) for c in query.all()]


@router.post(
    "/locomotive-classes",
    response_model=LocomotiveClassOut,
    status_code=status.HTTP_201_CREATED,
)
def create_locomotive_class(
    payload: LocomotiveClassCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> LocomotiveClassOut:
    code = payload.class_code.strip().upper()
    if db.query(LocomotiveClass).filter(LocomotiveClass.class_code == code).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Locomotive class '{code}' already exists.",
        )
    obj = LocomotiveClass(**payload.model_dump(exclude={"class_code"}), class_code=code)
    db.add(obj)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="LOCO_CLASS_CREATED",
        entity_type="LOCOMOTIVE_CLASS",
        entity_id=code,
        summary=f"Added locomotive class {code} ({payload.horsepower} HP)",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(obj)
    return LocomotiveClassOut.model_validate(obj)


@router.get("/locomotives", response_model=list[LocomotiveOut])
def list_locomotives(
    status_filter: str | None = Query(default=None, alias="status"),
    traction_type: str | None = None,
    dfc_only: bool = False,
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[LocomotiveOut]:
    query = db.query(Locomotive).join(LocomotiveClass).order_by(Locomotive.loco_number.asc())
    if status_filter:
        query = query.filter(Locomotive.status == status_filter)
    if traction_type:
        query = query.filter(LocomotiveClass.traction_type == traction_type)
    if dfc_only:
        query = query.filter(
            Locomotive.dfc_authorized.is_(True),
            LocomotiveClass.dfc_compatible.is_(True),
        )
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            Locomotive.loco_number.ilike(term) | LocomotiveClass.class_code.ilike(term)
        )
    return [LocomotiveOut.model_validate(loc) for loc in query.all()]


@router.post("/locomotives", response_model=LocomotiveOut, status_code=status.HTTP_201_CREATED)
def create_locomotive(
    payload: LocomotiveCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.OPERATIONS_CONTROLLER)),
) -> LocomotiveOut:
    cls_obj = db.get(LocomotiveClass, payload.class_id)
    if not cls_obj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Locomotive class not found."
        )
    num = payload.loco_number.strip().upper()
    if db.query(Locomotive).filter(Locomotive.loco_number == num).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Locomotive '{num}' already exists.",
        )
    if payload.current_terminal_id and not db.get(Terminal, payload.current_terminal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Terminal not found.")

    if cls_obj.is_retired_class and payload.status == "OPERATIONAL":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Historical class {cls_obj.class_code} cannot be registered as OPERATIONAL.",
        )

    loco = Locomotive(
        loco_number=num,
        class_id=cls_obj.id,
        railway_zone=payload.railway_zone.upper(),
        loco_shed=payload.loco_shed.upper(),
        status=payload.status,
        current_terminal_id=payload.current_terminal_id,
        dfc_authorized=payload.dfc_authorized and cls_obj.dfc_compatible,
        livery=payload.livery or cls_obj.default_livery,
        remarks=payload.remarks,
    )
    db.add(loco)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="LOCOMOTIVE_CREATED",
        entity_type="LOCOMOTIVE",
        entity_id=num,
        summary=f"Registered locomotive {num} ({cls_obj.class_code})",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(loco)
    return LocomotiveOut.model_validate(loco)


@router.patch("/locomotives/{loco_id}", response_model=LocomotiveOut)
def update_locomotive(
    loco_id: int,
    payload: LocomotiveUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> LocomotiveOut:
    loco = db.get(Locomotive, loco_id)
    if not loco:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Locomotive not found.")
    if payload.status is not None:
        if loco.loco_class.is_retired_class and payload.status == "OPERATIONAL":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Cannot set retired/historical class to OPERATIONAL.",
            )
        loco.status = payload.status
    if payload.railway_zone is not None:
        loco.railway_zone = payload.railway_zone.upper()
    if payload.loco_shed is not None:
        loco.loco_shed = payload.loco_shed.upper()
    if payload.dfc_authorized is not None:
        if payload.dfc_authorized and not loco.loco_class.dfc_compatible:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    f"Class {loco.loco_class.class_code} lacks DFC signalling/traction "
                    "compatibility."
                ),
            )
        loco.dfc_authorized = payload.dfc_authorized
    if payload.current_terminal_id is not None:
        loco.current_terminal_id = payload.current_terminal_id
    if payload.remarks is not None:
        loco.remarks = payload.remarks

    record_audit_log(
        db,
        actor=current_user,
        action="LOCOMOTIVE_UPDATED",
        entity_type="LOCOMOTIVE",
        entity_id=loco.loco_number,
        summary=f"Updated {loco.loco_number}: status={loco.status}, dfc={loco.dfc_authorized}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(loco)
    return LocomotiveOut.model_validate(loco)


@router.delete("/locomotives/{loco_id}", response_model=MessageResponse)
def delete_locomotive(
    loco_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> MessageResponse:
    loco = db.get(Locomotive, loco_id)
    if not loco:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Locomotive not found.")
    num = loco.loco_number
    db.delete(loco)
    record_audit_log(
        db,
        actor=current_user,
        action="LOCOMOTIVE_DELETED",
        entity_type="LOCOMOTIVE",
        entity_id=num,
        summary=f"Removed locomotive {num}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return MessageResponse(message=f"Locomotive {num} removed.")


@router.post(
    "/locomotives/{loco_id}/maintenance",
    response_model=LocomotiveMaintenanceOut,
    status_code=status.HTTP_201_CREATED,
)
def add_maintenance_log(
    loco_id: int,
    schedule_type: str,
    shed_code: str,
    summary: str,
    cleared_for_service: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> LocomotiveMaintenanceOut:
    loco = db.get(Locomotive, loco_id)
    if not loco:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Locomotive not found.")
    entry = LocomotiveMaintenanceLog(
        locomotive_id=loco.id,
        schedule_type=schedule_type.upper(),
        shed_code=shed_code.upper(),
        summary=summary,
        cleared_for_service=cleared_for_service,
    )
    db.add(entry)
    if not cleared_for_service:
        loco.status = "UNDER_MAINTENANCE"
    elif loco.status == "UNDER_MAINTENANCE" and not loco.loco_class.is_retired_class:
        loco.status = "OPERATIONAL"
    record_audit_log(
        db,
        actor=current_user,
        action="LOCO_MAINTENANCE_LOGGED",
        entity_type="LOCOMOTIVE",
        entity_id=loco.loco_number,
        summary=f"{loco.loco_number}: {schedule_type} at {shed_code}",
    )
    db.commit()
    db.refresh(entry)
    return LocomotiveMaintenanceOut.model_validate(entry)


@router.get("/reports/locomotives.csv")
def export_locomotives_csv(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Loco Number",
            "Class",
            "Traction",
            "HP",
            "Axle Load (t)",
            "Status",
            "Zone",
            "Shed",
            "DFC Authorized",
            "Signalling",
        ]
    )
    for loc in db.query(Locomotive).order_by(Locomotive.loco_number.asc()).all():
        writer.writerow(
            [
                loc.loco_number,
                loc.loco_class.class_code,
                loc.loco_class.traction_type,
                loc.loco_class.horsepower,
                loc.loco_class.axle_load_tonnes,
                loc.status,
                loc.railway_zone,
                loc.loco_shed,
                "YES" if loc.dfc_authorized else "NO",
                loc.loco_class.signalling_compatibility,
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="ir_demo_locomotives.csv"'},
    )
