"""Engineering validation engine for Indian Railways Locomotive-Wagon-Commodity-Route formations."""

from sqlalchemy.orm import Session

from app.models.commodity import Commodity
from app.models.dfc import DfcCorridor, DfcStation
from app.models.locomotive import Locomotive
from app.models.wagon_type import WagonType
from app.schemas.upgrade import (
    FormationValidateRequest,
    FormationValidationResult,
    RakePresetOut,
)

RAKE_PRESETS: list[RakePresetOut] = [
    RakePresetOut(
        code="BOXN_59_COAL",
        name="BOXN Standard 59-Wagon Coal Rake",
        wagon_type_code="BOXN",
        wagon_count=59,
        default_cargo_per_wagon_tonnes=58.0,
        recommended_commodity_code="COAL-THM",
        recommended_loco_class="WAG-9",
        description="Conventional Indian Railways 59-wagon BOXN bulk thermal coal rake (~632m).",
    ),
    RakePresetOut(
        code="BOXNHL_58_HEAVY",
        name="BOXNHL 58-Wagon High-Capacity DFC Rake",
        wagon_type_code="BOXNHL",
        wagon_count=58,
        default_cargo_per_wagon_tonnes=70.5,
        recommended_commodity_code="COAL-THM",
        recommended_loco_class="WAG-12B",
        description="High-capacity 22.9t axle-load stainless-steel coal rake for EDFC/heavy trunk.",
    ),
    RakePresetOut(
        code="BCN_42_COVERED",
        name="BCN 42-Wagon Covered Grain / Cement Rake",
        wagon_type_code="BCN",
        wagon_count=42,
        default_cargo_per_wagon_tonnes=54.0,
        recommended_commodity_code="FOOD-WHT",
        recommended_loco_class="WAG-9",
        description="Weather-protected covered rake for bagged foodgrains, cement, or fertilisers.",
    ),
    RakePresetOut(
        code="BOBRN_58_RAPID",
        name="BOBRN 58-Wagon Rapid Bottom-Discharge Rake",
        wagon_type_code="BOBRN",
        wagon_count=58,
        default_cargo_per_wagon_tonnes=55.5,
        recommended_commodity_code="COAL-THM",
        recommended_loco_class="WAG-9HH",
        description="Merry-go-round / power-house rapid bottom-discharge coal hopper formation.",
    ),
    RakePresetOut(
        code="BLCS_45_DFC",
        name="BLCS 45-Wagon Double-Stack Container Rake",
        wagon_type_code="BLCS",
        wagon_count=45,
        default_cargo_per_wagon_tonnes=58.0,
        recommended_commodity_code="CONT-EXIM",
        recommended_loco_class="WAG-12B",
        description="WDFC high-rise 2x25kV OHE cleared double-stack ISO container formation.",
    ),
    RakePresetOut(
        code="BTPN_48_POL",
        name="BTPN 48-Wagon Petroleum Tanker Rake",
        wagon_type_code="BTPN",
        wagon_count=48,
        default_cargo_per_wagon_tonnes=54.0,
        recommended_commodity_code="POL-HSD",
        recommended_loco_class="WAG-9H",
        description="Class-3 flammable liquid POL tanker rake with twin-pipe air brake.",
    ),
    RakePresetOut(
        code="BCACBM_25_AUTO",
        name="BCACBM 25-Car Auto Carrier Rake",
        wagon_type_code="BCACBM",
        wagon_count=25,
        default_cargo_per_wagon_tonnes=14.5,
        recommended_commodity_code="AUTO-CAR",
        recommended_loco_class="WAG-9H",
        description="Enclosed bi-level automobile carrier formation (~589m).",
    ),
]


def validate_freight_formation(
    db: Session, payload: FormationValidateRequest
) -> FormationValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    lead_loco = db.get(Locomotive, payload.lead_locomotive_id)
    if not lead_loco:
        raise ValueError("Lead locomotive not found.")
    banking_loco = (
        db.get(Locomotive, payload.banking_locomotive_id) if payload.banking_locomotive_id else None
    )
    if payload.banking_locomotive_id and not banking_loco:
        raise ValueError("Banking / second locomotive not found.")

    corridor = db.get(DfcCorridor, payload.corridor_id)
    origin = db.get(DfcStation, payload.origin_station_id)
    dest = db.get(DfcStation, payload.destination_station_id)
    commodity = db.get(Commodity, payload.commodity_id)
    if not corridor or not origin or not dest or not commodity:
        raise ValueError("Corridor, origin/destination station, or commodity not found.")
    if origin.id == dest.id:
        errors.append("Origin station and destination station cannot be the same.")

    # 1. Operational vs Proposed Corridor check
    if not corridor.is_operational or corridor.status == "PROPOSED":
        errors.append(
            f"Corridor '{corridor.code}' is marked {corridor.status} (planning layer only) "
            "and cannot host active revenue freight dispatches."
        )
    if origin.section_status == "PROPOSED" or dest.section_status == "PROPOSED":
        errors.append("Origin or destination station lies in a PROPOSED non-operational section.")

    # 2. Locomotive Status & DFC Compatibility Checks
    for label, loco in [("Lead", lead_loco), ("Banking/MU", banking_loco)]:
        if loco is None:
            continue
        cls = loco.loco_class
        if cls.is_retired_class or loco.status in {"RETIRED", "PRESERVED"}:
            errors.append(
                f"{label} locomotive {loco.loco_number} ({cls.class_code}) has status "
                f"'{loco.status}' / historical retired class and cannot haul revenue trains."
            )
        if loco.status == "UNDER_MAINTENANCE":
            errors.append(f"{label} locomotive {loco.loco_number} is currently UNDER_MAINTENANCE.")
        if cls.service_category == "SHUNTING":
            errors.append(
                f"{label} locomotive {loco.loco_number} ({cls.class_code}) is a SHUNTING-only "
                "unit restricted to yards/sidings and prohibited on mainline corridors."
            )
        if corridor.code in {"WDFC", "EDFC"}:
            if not cls.dfc_compatible or not loco.dfc_authorized:
                errors.append(
                    f"{label} locomotive {loco.loco_number} ({cls.class_code}) is NOT "
                    f"authorized/signalling-compatible for {corridor.code} "
                    f"({cls.signalling_compatibility})."
                )
            if cls.traction_type == "DIESEL":
                warnings.append(
                    f"{label} diesel locomotive {loco.loco_number} on electrified {corridor.code}: "
                    "allowed only under emergency OHE block or feeder transition clearance."
                )
        if cls.axle_load_tonnes > corridor.max_axle_load_tonnes:
            errors.append(
                f"{label} locomotive axle load ({cls.axle_load_tonnes}t) exceeds corridor "
                f"limit ({corridor.max_axle_load_tonnes}t)."
            )

    if payload.multi_unit_mode != "SINGLE" and not banking_loco:
        errors.append(
            f"Multi-unit mode '{payload.multi_unit_mode}' requires selecting "
            "a second/banking locomotive."
        )

    # 3. Wagon Type, Payload, Commodity, Hazmat & Mixing Rules
    wt_cache = {w.type_code: w for w in db.query(WagonType).all()}

    total_tare = 0.0
    total_cargo = 0.0
    total_wagon_len_m = 0.0
    max_wagon_axle = 0.0
    operative_brakes = 0
    min_wagon_speed = 130
    categories_present: set[str] = set()
    couplers_present: set[str] = set()
    hazmat_present: set[str] = set()

    for idx, item in enumerate(payload.wagons, start=1):
        wt = wt_cache.get(item.wagon_type_code)
        if not wt:
            errors.append(f"Position {idx}: Unknown wagon type '{item.wagon_type_code}'.")
            continue

        categories_present.add(wt.category)
        couplers_present.add(wt.coupler_type)
        if wt.hazmat_class:
            hazmat_present.add(wt.hazmat_class)

        if item.cargo_tonnes > wt.permissible_payload_tonnes:
            errors.append(
                f"Pos {idx} ({wt.type_code}): Loaded cargo {item.cargo_tonnes}t exceeds "
                f"RDSO permissible payload ({wt.permissible_payload_tonnes}t)."
            )

        # Check commodity compatibility (BRAKE_VAN is always allowed at tail)
        category_aliases = {
            "ENERGY": "COAL",
            "BULK_MINERAL": "IRON_ORE",
            "INDUSTRIAL": "CEMENT",
            "AGRICULTURE": "FOOD_GRAINS",
            "CONTAINER": "CONTAINERS",
        }
        effective_category = category_aliases.get(commodity.category, commodity.category)
        allowed_comms = {c.strip() for c in wt.compatible_commodities.split(",")}
        if "BRAKE_VAN" not in allowed_comms and effective_category not in allowed_comms:
            errors.append(
                f"Pos {idx} ({wt.type_code}): Wagon is not certified for commodity category "
                f"'{effective_category}' (permitted: {wt.compatible_commodities})."
            )

        if corridor.code in {"WDFC", "EDFC"} and not wt.dfc_compatible:
            errors.append(
                f"Pos {idx} ({wt.type_code}): Wagon design is restricted to CONVENTIONAL_ONLY "
                f"and not cleared for {corridor.code}."
            )

        wagon_gross = wt.tare_tonnes + item.cargo_tonnes
        calc_axle = wagon_gross / max(wt.num_axles, 1)
        max_wagon_axle = max(max_wagon_axle, calc_axle)
        if calc_axle > corridor.max_axle_load_tonnes:
            errors.append(
                f"Pos {idx} ({wt.type_code}): Calculated axle load {calc_axle:.2f}t exceeds "
                f"{corridor.code} track limit ({corridor.max_axle_load_tonnes}t)."
            )

        total_tare += wt.tare_tonnes
        total_cargo += item.cargo_tonnes
        total_wagon_len_m += wt.length_mm / 1000.0
        min_wagon_speed = min(min_wagon_speed, wt.max_speed_kmph)
        if item.brake_operative:
            operative_brakes += 1

    # Incompatible wagon mixing & brake continuity checks
    non_special_cats = categories_present - {"SPECIAL"}
    if len(non_special_cats) > 1:
        if "TANK" in non_special_cats:
            errors.append(
                "Safety violation: Tank/hazmat wagons cannot be mixed with non-tank wagons "
                f"({', '.join(sorted(non_special_cats))}) in the same rake."
            )
        else:
            warnings.append(
                f"Mixed wagon families in formation ({', '.join(sorted(non_special_cats))}): "
                "verify marshalling order and buffing-force stability."
            )

    if len(couplers_present) > 1:
        warnings.append(
            f"Multiple coupler standards detected ({', '.join(sorted(couplers_present))}): "
            "ensure transition/match-truck compatibility."
        )

    if commodity.hazardous and not hazmat_present:
        warnings.append(
            f"Commodity '{commodity.name}' is marked hazardous; confirm tank/vessel certification."
        )

    wagon_count = len(payload.wagons)
    brake_pct = round((operative_brakes / max(wagon_count, 1)) * 100.0, 1)
    if brake_pct < 90.0:
        errors.append(
            f"Brake continuity is {brake_pct}% (< 90% minimum required for freight dispatch)."
        )
    elif brake_pct < 100.0:
        warnings.append(f"Brake continuity at {brake_pct}% — isolated wagon brake valves present.")

    # 4. Physics, Train Length, Terminal Loop Capacity, and Horsepower Check
    loco_len_m = 35.0 if lead_loco.loco_class.class_code in {"WAG-12B", "WAG-11"} else 21.5
    if banking_loco:
        loco_len_m += 21.5

    total_length_m = round(total_wagon_len_m + loco_len_m, 1)
    max_loop_m = min(origin.max_train_length_m, dest.max_train_length_m)
    if total_length_m > max_loop_m:
        errors.append(
            f"Train length ({total_length_m}m) exceeds station/loop-line capacity "
            f"({max_loop_m}m at {origin.station_code}/{dest.station_code})."
        )

    loco_weight = lead_loco.loco_class.total_weight_tonnes + (
        banking_loco.loco_class.total_weight_tonnes if banking_loco else 0.0
    )
    gross_weight = round(total_tare + total_cargo + loco_weight, 2)

    # Required HP estimate: rolling resistance (~1.8 kg/t) + gradient resistance (10 kg/t per 1%)
    # converted to power at balancing speed (~55-65 km/h)
    available_hp = lead_loco.loco_class.horsepower + (
        banking_loco.loco_class.horsepower if banking_loco else 0
    )
    required_hp = int(
        max(
            1800,
            round(gross_weight * (0.65 + payload.ruling_gradient_pct * 0.75)),
        )
    )
    if available_hp < required_hp:
        errors.append(
            f"Insufficient traction power: available {available_hp} HP < required {required_hp} HP"
            f" for {gross_weight:.0f}t gross on {payload.ruling_gradient_pct}% ruling gradient. "
            "Add double-heading/banking or use WAG-12B / WAG-9HH."
        )
    elif available_hp < required_hp * 1.12:
        warnings.append(
            f"Tight power margin ({available_hp} HP vs {required_hp} HP required): "
            "expect reduced balancing speed on grades."
        )

    est_dist = round(abs(dest.chainage_km - origin.chainage_km), 1)
    if est_dist < 10.0:
        est_dist = 250.0

    max_speed = min(
        lead_loco.loco_class.max_speed_kmph,
        min_wagon_speed,
        100 if corridor.code in {"WDFC", "EDFC"} else 75,
    )

    return FormationValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        wagon_count=wagon_count,
        total_length_m=total_length_m,
        total_tare_tonnes=round(total_tare, 2),
        total_cargo_tonnes=round(total_cargo, 2),
        gross_weight_tonnes=gross_weight,
        max_wagon_axle_load_tonnes=round(max_wagon_axle, 2),
        loco_axle_load_tonnes=max(
            lead_loco.loco_class.axle_load_tonnes,
            banking_loco.loco_class.axle_load_tonnes if banking_loco else 0.0,
        ),
        required_hp=required_hp,
        available_hp=available_hp,
        brake_continuity_pct=brake_pct,
        max_permissible_speed_kmph=max_speed,
        estimated_distance_km=est_dist,
    )
