import csv
import io
import json
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.security import OPERATIONAL_ROLES, UserRole
from app.db.session import get_db
from app.models.commodity import Commodity
from app.models.dfc import DfcCorridor, DfcStation, TrackSection
from app.models.freight_train import FreightTrain, TrainFormationItem, TrainMovement
from app.models.locomotive import Locomotive
from app.models.user import User
from app.models.wagon_type import WagonType
from app.schemas.upgrade import (
    DfcCorridorOut,
    DfcStationCreate,
    DfcStationOut,
    FormationValidateRequest,
    FormationValidationResult,
    FreightTrainCreate,
    FreightTrainOut,
    RakePresetOut,
    TrackSectionOut,
    TrainDispatchAction,
)
from app.services.audit_service import record_audit_log
from app.services.formation_validator import RAKE_PRESETS, validate_freight_formation

router = APIRouter(tags=["DFC Network & Freight Trains"])


@router.get("/dfc/corridors", response_model=list[DfcCorridorOut])
def list_corridors(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[DfcCorridorOut]:
    items = db.query(DfcCorridor).order_by(DfcCorridor.id.asc()).all()
    return [DfcCorridorOut.model_validate(c) for c in items]


@router.get("/dfc/stations", response_model=list[DfcStationOut])
def list_dfc_stations(
    corridor_code: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[DfcStationOut]:
    query = db.query(DfcStation).join(DfcCorridor).order_by(DfcStation.chainage_km.asc())
    if corridor_code:
        query = query.filter(DfcCorridor.code == corridor_code.upper())
    return [DfcStationOut.model_validate(s) for s in query.all()]


@router.post("/dfc/stations", response_model=DfcStationOut, status_code=status.HTTP_201_CREATED)
def create_dfc_station(
    payload: DfcStationCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> DfcStationOut:
    if not db.get(DfcCorridor, payload.corridor_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Corridor not found.")
    code = payload.station_code.strip().upper()
    if db.query(DfcStation).filter(DfcStation.station_code == code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Station code exists.")
    st = DfcStation(
        **payload.model_dump(exclude={"station_code"}),
        station_code=code,
        yard_layout_notes=f"{payload.station_type} | {payload.loop_lines_count} loops",
    )
    db.add(st)
    db.flush()
    record_audit_log(
        db,
        actor=current_user,
        action="DFC_STATION_CREATED",
        entity_type="DFC_STATION",
        entity_id=code,
        summary=f"Added DFC station {code} ({payload.station_name})",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(st)
    return DfcStationOut.model_validate(st)


@router.get("/dfc/sections", response_model=list[TrackSectionOut])
def list_track_sections(
    corridor_code: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[TrackSectionOut]:
    query = db.query(TrackSection).join(DfcCorridor).order_by(TrackSection.id.asc())
    if corridor_code:
        query = query.filter(DfcCorridor.code == corridor_code.upper())
    return [TrackSectionOut.model_validate(sec) for sec in query.all()]


@router.get("/formations/presets", response_model=list[RakePresetOut])
def get_rake_presets(_: User = Depends(get_current_user)) -> list[RakePresetOut]:
    return RAKE_PRESETS


@router.post("/formations/validate", response_model=FormationValidationResult)
def preview_formation_validation(
    payload: FormationValidateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> FormationValidationResult:
    try:
        return validate_freight_formation(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/freight-trains", response_model=list[FreightTrainOut])
def list_freight_trains(
    status_filter: str | None = None,
    corridor_code: str | None = None,
    freight_category: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[FreightTrainOut]:
    query = db.query(FreightTrain).join(DfcCorridor).order_by(FreightTrain.created_at.desc())
    if status_filter:
        query = query.filter(FreightTrain.status == status_filter.upper())
    if corridor_code:
        query = query.filter(DfcCorridor.code == corridor_code.upper())
    if freight_category:
        query = query.filter(FreightTrain.freight_category == freight_category.upper())
    return [FreightTrainOut.model_validate(t) for t in query.all()]


@router.post(
    "/freight-trains",
    response_model=FreightTrainOut,
    status_code=status.HTTP_201_CREATED,
)
def create_freight_train(
    payload: FreightTrainCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> FreightTrainOut:
    try:
        validation = validate_freight_formation(
            db,
            FormationValidateRequest(
                lead_locomotive_id=payload.lead_locomotive_id,
                banking_locomotive_id=payload.banking_locomotive_id,
                multi_unit_mode=payload.multi_unit_mode,
                corridor_id=payload.corridor_id,
                origin_station_id=payload.origin_station_id,
                destination_station_id=payload.destination_station_id,
                commodity_id=payload.commodity_id,
                wagons=payload.wagons,
            ),
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    if not validation.is_valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=" | ".join(validation.errors),
        )

    commodity = db.get(Commodity, payload.commodity_id)
    corridor = db.get(DfcCorridor, payload.corridor_id)
    origin = db.get(DfcStation, payload.origin_station_id)
    dest = db.get(DfcStation, payload.destination_station_id)
    lead_loco = db.get(Locomotive, payload.lead_locomotive_id)
    assert commodity and corridor and origin and dest and lead_loco

    train_num = (
        payload.train_number.strip().upper()
        if payload.train_number
        else f"{corridor.code}-{commodity.category[:4]}-{secrets.randbelow(899) + 100}"
    )
    if db.query(FreightTrain).filter(FreightTrain.train_number == train_num).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Freight train '{train_num}' already exists.",
        )

    wt_cache = {w.type_code: w for w in db.query(WagonType).all()}
    primary_wagon_code = payload.wagons[0].wagon_type_code
    sched_dep = payload.scheduled_departure or (datetime.now(UTC) + timedelta(hours=1))
    eta = sched_dep + timedelta(
        hours=max(
            2,
            round(
                validation.estimated_distance_km
                / max(validation.max_permissible_speed_kmph * 0.65, 35)
            ),
        )
    )

    tr = FreightTrain(
        train_number=train_num,
        train_name=payload.train_name,
        freight_category=commodity.category,
        commodity_id=commodity.id,
        corridor_id=corridor.id,
        origin_station_id=origin.id,
        destination_station_id=dest.id,
        current_station_id=origin.id,
        next_station_id=dest.id,
        lead_locomotive_id=lead_loco.id,
        banking_locomotive_id=payload.banking_locomotive_id,
        multi_unit_mode=payload.multi_unit_mode,
        rake_preset_code=payload.rake_preset_code,
        wagon_type_code=primary_wagon_code,
        wagon_count=validation.wagon_count,
        total_length_m=validation.total_length_m,
        total_tare_tonnes=validation.total_tare_tonnes,
        total_cargo_tonnes=validation.total_cargo_tonnes,
        gross_weight_tonnes=validation.gross_weight_tonnes,
        calculated_axle_load_tonnes=validation.max_wagon_axle_load_tonnes,
        required_hp=validation.required_hp,
        available_hp=validation.available_hp,
        brake_continuity_pct=validation.brake_continuity_pct,
        status="PLANNED",
        current_speed_kmph=0.0,
        direction=payload.direction,
        distance_travelled_km=0.0,
        total_distance_km=validation.estimated_distance_km,
        scheduled_departure=sched_dep,
        eta=eta,
        loading_terminal_code=payload.loading_terminal_code or origin.station_code,
        unloading_terminal_code=payload.unloading_terminal_code or dest.station_code,
        scheduled_route_note=f"{corridor.code}: {origin.station_code} -> {dest.station_code}",
        actual_route_note=f"{corridor.code}: {origin.station_code} -> {dest.station_code}",
        interchange_handover_note=payload.interchange_handover_note,
        validation_warnings_json=json.dumps(validation.warnings),
        is_simulation=True,
        created_by_id=current_user.id,
    )
    db.add(tr)
    db.flush()

    for idx, w in enumerate(payload.wagons, start=1):
        wt = wt_cache[w.wagon_type_code]
        db.add(
            TrainFormationItem(
                train_id=tr.id,
                position=idx,
                wagon_number_label=w.wagon_number_label or f"{wt.type_code}-SIM-{idx:03d}",
                wagon_type_code=wt.type_code,
                tare_tonnes=wt.tare_tonnes,
                cargo_tonnes=w.cargo_tonnes,
                length_m=round(wt.length_mm / 1000.0, 2),
                brake_operative=w.brake_operative,
            )
        )

    db.add(
        TrainMovement(
            train_id=tr.id,
            station_id=origin.id,
            movement_type="FORMATION_SAVED",
            speed_kmph=0.0,
            notes=(
                f"Validated formation saved with {lead_loco.loco_number} "
                f"({tr.wagon_count} wagons)"
            ),
            recorded_by_id=current_user.id,
        )
    )
    record_audit_log(
        db,
        actor=current_user,
        action="FREIGHT_TRAIN_CREATED",
        entity_type="FREIGHT_TRAIN",
        entity_id=tr.train_number,
        summary=(
            f"Created freight train {tr.train_number} on {corridor.code} "
            f"({tr.gross_weight_tonnes}t)"
        ),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(tr)
    return FreightTrainOut.model_validate(tr)


@router.post("/freight-trains/{train_id}/dispatch", response_model=FreightTrainOut)
def dispatch_freight_train(
    train_id: int,
    payload: TrainDispatchAction,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*OPERATIONAL_ROLES)),
) -> FreightTrainOut:
    tr = db.get(FreightTrain, train_id)
    if not tr:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Freight train not found."
        )
    if tr.status in {"COMPLETED", "CANCELLED"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Cannot dispatch train already in '{tr.status}' state.",
        )

    now = datetime.now(UTC)
    action_to_status = {
        "START_LOADING": "LOADING",
        "MARK_READY": "READY",
        "DEPART": "DEPARTED",
        "ADVANCE_SECTION": "RUNNING",
        "LOOP_ENTRY": "STOPPED",
        "CROSSING_HOLD": "STOPPED",
        "OVERTAKE": "RUNNING",
        "DETAIN": "DETAINED",
        "ARRIVE": "ARRIVED",
        "UNLOAD": "UNLOADING",
        "COMPLETE": "COMPLETED",
        "CANCEL": "CANCELLED",
        "INTERCHANGE_HANDOVER": tr.status,
    }
    tr.status = action_to_status[payload.action]
    if payload.station_id:
        st = db.get(DfcStation, payload.station_id)
        if not st:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Station not found.")
        tr.current_station_id = st.id
    if payload.action == "DEPART" and not tr.actual_departure:
        tr.actual_departure = now
    if payload.action in {"ADVANCE_SECTION", "OVERTAKE", "RUNNING"}:
        tr.current_speed_kmph = max(payload.speed_kmph, 45.0)
        tr.distance_travelled_km = min(
            tr.total_distance_km,
            round(tr.distance_travelled_km + max(tr.total_distance_km * 0.18, 45.0), 1),
        )
    elif payload.action in {"LOOP_ENTRY", "CROSSING_HOLD", "DETAIN", "ARRIVE", "COMPLETE"}:
        tr.current_speed_kmph = 0.0
    if payload.action == "ARRIVE":
        tr.current_station_id = tr.destination_station_id
        tr.distance_travelled_km = tr.total_distance_km
    if payload.action == "INTERCHANGE_HANDOVER":
        tr.interchange_handover_note = (
            payload.notes or f"DFCCIL <-> IR Interchange executed at {now.strftime('%H:%M UTC')}"
        )

    if payload.delay_minutes > 0:
        tr.delay_minutes += payload.delay_minutes

    db.add(
        TrainMovement(
            train_id=tr.id,
            station_id=tr.current_station_id,
            movement_type=payload.action,
            speed_kmph=tr.current_speed_kmph,
            delay_minutes=payload.delay_minutes,
            notes=payload.notes or f"Dispatcher executed {payload.action}",
            recorded_by_id=current_user.id,
        )
    )
    record_audit_log(
        db,
        actor=current_user,
        action=f"DISPATCH_{payload.action}",
        entity_type="FREIGHT_TRAIN",
        entity_id=tr.train_number,
        summary=f"{tr.train_number}: {payload.action} -> {tr.status}",
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(tr)
    return FreightTrainOut.model_validate(tr)


@router.get("/reports/dfc-performance.csv")
def export_dfc_performance_csv(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Train Number",
            "Name",
            "Corridor",
            "Category",
            "Loco",
            "Wagon Type",
            "Wagons",
            "Cargo (t)",
            "Gross (t)",
            "Status",
            "Speed (km/h)",
            "Delay (min)",
            "Simulation Mode",
        ]
    )
    for t in db.query(FreightTrain).order_by(FreightTrain.id.asc()).all():
        writer.writerow(
            [
                t.train_number,
                t.train_name,
                t.corridor.code if t.corridor else "",
                t.freight_category,
                t.lead_locomotive.loco_number if t.lead_locomotive else "",
                t.wagon_type_code,
                t.wagon_count,
                t.total_cargo_tonnes,
                t.gross_weight_tonnes,
                t.status,
                t.current_speed_kmph,
                t.delay_minutes,
                "SIMULATED" if t.is_simulation else "LIVE",
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="dfc_freight_trains_report.csv"'},
    )
