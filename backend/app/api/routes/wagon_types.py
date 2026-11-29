import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.security import UserRole
from app.db.session import get_db
from app.models.user import User
from app.models.wagon_type import WagonType
from app.schemas.upgrade import WagonTypeCreate, WagonTypeOut
from app.services.audit_service import record_audit_log

router = APIRouter(tags=["Wagon Master Catalogue"])


@router.get("/wagon-types", response_model=list[WagonTypeOut])
def list_wagon_types(
    category: str | None = None,
    dfc_only: bool = False,
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[WagonTypeOut]:
    query = db.query(WagonType).order_by(WagonType.category.asc(), WagonType.type_code.asc())
    if category:
        query = query.filter(WagonType.category == category.upper())
    if dfc_only:
        query = query.filter(WagonType.dfc_compatible.is_(True))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            WagonType.type_code.ilike(term)
            | WagonType.full_name.ilike(term)
            | WagonType.compatible_commodities.ilike(term)
        )
    return [WagonTypeOut.model_validate(w) for w in query.all()]


@router.post("/wagon-types", response_model=WagonTypeOut, status_code=status.HTTP_201_CREATED)
def create_wagon_type(
    payload: WagonTypeCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> WagonTypeOut:
    code = payload.type_code.strip().upper()
    if db.query(WagonType).filter(WagonType.type_code == code).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Wagon type '{code}' already exists.",
        )
    wt = WagonType(
        **payload.model_dump(exclude={"type_code"}),
        type_code=code,
        gross_weight_tonnes=round(payload.tare_tonnes + payload.permissible_payload_tonnes, 2),
        route_compatibility="WDFC,EDFC,CONVENTIONAL"
        if payload.dfc_compatible
        else "CONVENTIONAL_ONLY",
    )
    db.add(wt)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="WAGON_TYPE_CREATED",
        entity_type="WAGON_TYPE",
        entity_id=code,
        summary=f"Created wagon specification {code} ({payload.category})",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(wt)
    return WagonTypeOut.model_validate(wt)


@router.patch("/wagon-types/{wt_id}", response_model=WagonTypeOut)
def update_wagon_type(
    wt_id: int,
    payload: WagonTypeCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> WagonTypeOut:
    wt = db.get(WagonType, wt_id)
    if not wt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wagon type not found.")
    for field, val in payload.model_dump().items():
        setattr(wt, field, val)
    wt.type_code = payload.type_code.strip().upper()
    wt.gross_weight_tonnes = round(wt.tare_tonnes + wt.permissible_payload_tonnes, 2)
    record_audit_log(
        db,
        actor=current_user,
        action="WAGON_TYPE_UPDATED",
        entity_type="WAGON_TYPE",
        entity_id=wt.type_code,
        summary=f"Updated RDSO spec {wt.type_code}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(wt)
    return WagonTypeOut.model_validate(wt)


@router.get("/reports/wagon-catalogue.csv")
def export_wagon_catalogue_csv(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Code",
            "Full Name",
            "Category",
            "Tare (t)",
            "Payload (t)",
            "Axle Load (t)",
            "Length (mm)",
            "Bogie",
            "Brake",
            "Compatible Commodities",
            "DFC Compatible",
            "Provenance",
        ]
    )
    for w in (
        db.query(WagonType).order_by(WagonType.category.asc(), WagonType.type_code.asc()).all()
    ):
        writer.writerow(
            [
                w.type_code,
                w.full_name,
                w.category,
                w.tare_tonnes,
                w.permissible_payload_tonnes,
                w.axle_load_tonnes,
                w.length_mm,
                w.bogie_type,
                w.brake_system,
                w.compatible_commodities,
                "YES" if w.dfc_compatible else "NO",
                w.spec_provenance,
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rdso_wagon_catalogue_demo.csv"'},
    )
