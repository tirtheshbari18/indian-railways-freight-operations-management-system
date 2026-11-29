import csv
import io
import json
from datetime import UTC, date, datetime, timedelta

from sqlalchemy.orm import Session

from app.models.commodity import Commodity
from app.models.consignment import Consignment
from app.models.event import OperationalEvent
from app.models.party import Party
from app.models.terminal import Terminal
from app.models.user import User
from app.models.wagon import Wagon
from app.schemas.analytics import ImportResultOut, ImportRowError


def import_consignments_csv(db: Session, raw_bytes: bytes, actor: User) -> ImportResultOut:
    """Validate and import consignment bookings from CSV bytes."""
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    terminals_by_code = {t.code: t for t in db.query(Terminal).all()}
    parties_by_code = {p.party_code: p for p in db.query(Party).all()}
    commodities_by_code = {c.code: c for c in db.query(Commodity).all()}
    existing_rrs = {r[0] for r in db.query(Consignment.rr_number).all()}

    errors: list[ImportRowError] = []
    created_ids: list[str] = []
    skipped = 0

    for idx, row in enumerate(reader, start=2):
        rr_number = (row.get("rr_number") or "").strip().upper()
        try:
            if not rr_number:
                raise ValueError("Missing rr_number.")
            if rr_number in existing_rrs:
                raise ValueError(f"Duplicate rr_number '{rr_number}'.")

            consignor = parties_by_code.get((row.get("consignor_code") or "").strip().upper())
            consignee = parties_by_code.get((row.get("consignee_code") or "").strip().upper())
            origin = terminals_by_code.get((row.get("origin_terminal_code") or "").strip().upper())
            dest = terminals_by_code.get(
                (row.get("destination_terminal_code") or "").strip().upper()
            )
            commodity = commodities_by_code.get((row.get("commodity_code") or "").strip().upper())

            if not consignor or not consignee:
                raise ValueError("Invalid consignor_code or consignee_code.")
            if not origin or not dest or origin.id == dest.id:
                raise ValueError("Invalid or identical origin/destination terminal codes.")
            if not commodity:
                raise ValueError("Invalid commodity_code.")

            wagons_req = int(row.get("wagon_count_requested") or 0)
            weight_tonnes = float(row.get("weight_tonnes") or 0)
            distance_km = float(row.get("distance_km") or 0)
            priority = (row.get("priority") or "STANDARD").strip().upper()

            if wagons_req < 1 or wagons_req > 60:
                raise ValueError("wagon_count_requested must be between 1 and 60.")
            if weight_tonnes <= 0 or distance_km <= 0:
                raise ValueError("weight_tonnes and distance_km must be positive.")
            if priority not in {"STANDARD", "PRIORITY", "ESSENTIAL"}:
                raise ValueError("priority must be STANDARD, PRIORITY, or ESSENTIAL.")

            freight_inr = round(
                weight_tonnes * distance_km * commodity.standard_rate_per_tonne_km, 2
            )
            consignment = Consignment(
                rr_number=rr_number,
                consignor_id=consignor.id,
                consignee_id=consignee.id,
                origin_terminal_id=origin.id,
                destination_terminal_id=dest.id,
                commodity_id=commodity.id,
                wagon_count_requested=wagons_req,
                weight_tonnes=weight_tonnes,
                distance_km=distance_km,
                freight_amount_inr=freight_inr,
                priority=priority,
                status="BOOKED",
                expected_delivery_at=(
                    datetime.now(UTC) + timedelta(hours=max(12, int(distance_km / 35)))
                ),
                remarks=(row.get("remarks") or "Imported via CSV template").strip()[:450],
                is_demo_data=True,
                created_by_id=actor.id,
            )
            db.add(consignment)
            db.flush()
            db.add(
                OperationalEvent(
                    consignment_id=consignment.id,
                    terminal_id=origin.id,
                    event_type="BOOKING_CREATED",
                    remarks=f"Bulk CSV import booking by {actor.username}",
                    recorded_by_id=actor.id,
                )
            )
            existing_rrs.add(rr_number)
            created_ids.append(rr_number)
        except Exception as exc:
            skipped += 1
            errors.append(
                ImportRowError(
                    row_number=idx,
                    identifier=rr_number or f"row-{idx}",
                    error=str(exc),
                )
            )

    return ImportResultOut(
        imported_count=len(created_ids),
        skipped_count=skipped,
        errors=errors,
        created_ids=created_ids,
    )


def import_wagons_json(db: Session, raw_bytes: bytes) -> ImportResultOut:
    """Validate and import wagon inventory records from JSON bytes."""
    try:
        payload = json.loads(raw_bytes.decode("utf-8-sig"))
    except Exception as exc:
        return ImportResultOut(
            imported_count=0,
            skipped_count=1,
            errors=[ImportRowError(row_number=1, identifier="json", error=f"Invalid JSON: {exc}")],
            created_ids=[],
        )

    if not isinstance(payload, list):
        return ImportResultOut(
            imported_count=0,
            skipped_count=1,
            errors=[
                ImportRowError(
                    row_number=1,
                    identifier="json",
                    error="JSON root must be an array of wagon objects.",
                )
            ],
            created_ids=[],
        )

    terminals_by_code = {t.code: t for t in db.query(Terminal).all()}
    existing_wagons = {w[0] for w in db.query(Wagon.wagon_number).all()}
    allowed_types = {"BOXN", "BCN", "BCNA", "BTPN", "BLC", "BRN"}
    allowed_statuses = {"AVAILABLE", "SICK_LINE"}

    errors: list[ImportRowError] = []
    created_ids: list[str] = []
    skipped = 0

    for idx, item in enumerate(payload, start=1):
        wagon_num = str(item.get("wagon_number", "")).strip().upper()
        try:
            if not wagon_num:
                raise ValueError("Missing wagon_number.")
            if wagon_num in existing_wagons:
                raise ValueError(f"Duplicate wagon_number '{wagon_num}'.")
            w_type = str(item.get("wagon_type", "")).strip().upper()
            if w_type not in allowed_types:
                raise ValueError(f"Invalid wagon_type '{w_type}'.")
            tare = float(item.get("tare_tonnes", 0))
            cap = float(item.get("carrying_capacity_tonnes", 0))
            if tare <= 5 or cap <= 10:
                raise ValueError("tare_tonnes (>5) and carrying_capacity_tonnes (>10) invalid.")
            w_status = str(item.get("status", "AVAILABLE")).strip().upper()
            if w_status not in allowed_statuses:
                raise ValueError("Imported wagon status must be AVAILABLE or SICK_LINE.")

            term_code = str(item.get("current_terminal_code", "")).strip().upper()
            terminal = terminals_by_code.get(term_code)
            if term_code and not terminal:
                raise ValueError(f"Unknown terminal code '{term_code}'.")

            fitness_raw = item.get("fitness_valid_until")
            fitness_date = date.fromisoformat(fitness_raw) if fitness_raw else None

            wagon = Wagon(
                wagon_number=wagon_num,
                wagon_type=w_type,
                tare_tonnes=tare,
                carrying_capacity_tonnes=cap,
                status=w_status,
                current_terminal_id=terminal.id if terminal else None,
                fitness_valid_until=fitness_date,
                remarks=str(item.get("remarks", "Imported via JSON template"))[:350],
            )
            db.add(wagon)
            existing_wagons.add(wagon_num)
            created_ids.append(wagon_num)
        except Exception as exc:
            skipped += 1
            errors.append(
                ImportRowError(
                    row_number=idx,
                    identifier=wagon_num or f"item-{idx}",
                    error=str(exc),
                )
            )

    return ImportResultOut(
        imported_count=len(created_ids),
        skipped_count=skipped,
        errors=errors,
        created_ids=created_ids,
    )
