from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.security import UserRole, hash_password
from app.models.audit import AuditLog
from app.models.commodity import Commodity
from app.models.consignment import Consignment
from app.models.event import OperationalEvent
from app.models.party import Party
from app.models.rake import Rake
from app.models.terminal import Terminal
from app.models.user import User
from app.models.wagon import Wagon

DEMO_USERS_META = [
    {
        "username": "admin_demo",
        "email": "admin.demo@foms-prototype.local",
        "full_name": "System Administrator (Demo)",
        "role": UserRole.ADMIN.value,
        "password": "DemoAdmin!2026",
        "description": (
            "Full administrative access, user management, unmasked commercial data & audit logs."
        ),
    },
    {
        "username": "ctrl_demo",
        "email": "controller.demo@foms-prototype.local",
        "full_name": "Divisional Freight Controller (Demo)",
        "role": UserRole.OPERATIONS_CONTROLLER.value,
        "password": "DemoCtrl!2026",
        "description": (
            "Manage bookings, rake allotments, dispatches, and delays (commercial PII masked)."
        ),
    },
    {
        "username": "yard_demo",
        "email": "yardmaster.demo@foms-prototype.local",
        "full_name": "Goods Shed Yard Master (Demo)",
        "role": UserRole.YARD_MASTER.value,
        "password": "DemoYard!2026",
        "description": (
            "Manage terminal wagons, rake formation, sick-line markings, and loading events."
        ),
    },
    {
        "username": "comm_demo",
        "email": "commercial.demo@foms-prototype.local",
        "full_name": "Chief Commercial Clerk (Demo)",
        "role": UserRole.COMMERCIAL_CLERK.value,
        "password": "DemoComm!2026",
        "description": (
            "Full booking, freight tariff, party GSTIN/contact access, and CSV/PDF reporting."
        ),
    },
    {
        "username": "audit_demo",
        "email": "auditor.demo@foms-prototype.local",
        "full_name": "Vigilance & Accounts Auditor (Demo)",
        "role": UserRole.AUDITOR.value,
        "password": "DemoAudit!2026",
        "description": (
            "Read-only inspection of operations, commercial data, analytics, and audit logs."
        ),
    },
    {
        "username": "cust_demo",
        "email": "viewer@demo-steelworks.local",
        "full_name": "Eastern Core Steel Viewer (Demo)",
        "role": UserRole.CUSTOMER_VIEWER.value,
        "password": "DemoCust!2026",
        "description": (
            "Restricted external viewer: sees only consignments belonging to Demo Steelworks."
        ),
    },
]


def seed_demo_data(db: Session) -> None:
    """Populate realistic synthetic/demo freight data if the database is empty."""
    from app.db.seed_catalogue import seed_master_catalogue

    if db.query(Terminal).first() is not None:
        seed_master_catalogue(db)
        return

    now = datetime.now(UTC)

    terminals = [
        Terminal(
            code="DDU-GS",
            name="Deen Dayal Upadhyaya Freight Shed (Demo)",
            terminal_type="GOODS_SHED",
            zone_code="ECR",
            division_code="DDU",
            state="Uttar Pradesh",
            capacity_rakes=6,
            loading_bays=4,
            latitude=25.2808,
            longitude=83.1182,
            is_synthetic=True,
        ),
        Terminal(
            code="TKD-ICD",
            name="Tughlakabad Inland Container Depot (Demo)",
            terminal_type="ICD",
            zone_code="NR",
            division_code="DLI",
            state="Delhi",
            capacity_rakes=8,
            loading_bays=5,
            latitude=28.5036,
            longitude=77.2917,
            is_synthetic=True,
        ),
        Terminal(
            code="JNPT-SDG",
            name="Nhava Sheva Port Rail Siding (Demo)",
            terminal_type="PRIVATE_SIDING",
            zone_code="CR",
            division_code="BB",
            state="Maharashtra",
            capacity_rakes=10,
            loading_bays=6,
            latitude=18.9502,
            longitude=72.9488,
            is_synthetic=True,
        ),
        Terminal(
            code="NGP-GS",
            name="Nagpur Ajni Freight Yard (Demo)",
            terminal_type="YARD",
            zone_code="CR",
            division_code="NGP",
            state="Maharashtra",
            capacity_rakes=7,
            loading_bays=4,
            latitude=21.1243,
            longitude=79.0882,
            is_synthetic=True,
        ),
        Terminal(
            code="BSP-SDG",
            name="Bilaspur Coal Loading Siding (Demo)",
            terminal_type="PRIVATE_SIDING",
            zone_code="SECR",
            division_code="BSP",
            state="Chhattisgarh",
            capacity_rakes=9,
            loading_bays=5,
            latitude=22.0797,
            longitude=82.1409,
            is_synthetic=True,
        ),
        Terminal(
            code="HWH-GS",
            name="Shalimar / Howrah Goods Terminal (Demo)",
            terminal_type="GOODS_SHED",
            zone_code="SER",
            division_code="KGP",
            state="West Bengal",
            capacity_rakes=6,
            loading_bays=3,
            latitude=22.5597,
            longitude=88.3168,
            is_synthetic=True,
        ),
        Terminal(
            code="VSKP-SDG",
            name="Visakhapatnam Ore & Port Siding (Demo)",
            terminal_type="PRIVATE_SIDING",
            zone_code="ECoR",
            division_code="WAT",
            state="Andhra Pradesh",
            capacity_rakes=8,
            loading_bays=4,
            latitude=17.6868,
            longitude=83.2185,
            is_synthetic=True,
        ),
    ]
    db.add_all(terminals)
    db.flush()
    t_map = {t.code: t for t in terminals}

    parties = [
        Party(
            party_code="PTY-DEMO-01",
            name="Eastern Core Steelworks Ltd (Demo)",
            party_type="BOTH",
            gstin="99DEMOA1234F1Z5",
            contact_person="Rajeshwar Kulkarni (Demo)",
            contact_email="logistics@demo-steelworks.local",
            contact_phone="+91-90000-11101",
            city="Bilaspur",
            credit_tier="PRIORITY_CREDIT",
        ),
        Party(
            party_code="PTY-DEMO-02",
            name="Vindhya Thermal Power Corp (Demo)",
            party_type="CONSIGNEE",
            gstin="99DEMOB5678G1Z2",
            contact_person="Ananya Deshmukh (Demo)",
            contact_email="fuel.supply@demo-power.local",
            contact_phone="+91-90000-11102",
            city="Prayagraj",
            credit_tier="PRIORITY_CREDIT",
        ),
        Party(
            party_code="PTY-DEMO-03",
            name="Deccan Cement & Infra Ltd (Demo)",
            party_type="BOTH",
            gstin="99DEMOC9012H1Z8",
            contact_person="Vikramaditya Nair (Demo)",
            contact_email="dispatch@demo-cement.local",
            contact_phone="+91-90000-11103",
            city="Nagpur",
            credit_tier="STANDARD",
        ),
        Party(
            party_code="PTY-DEMO-04",
            name="Bharat Agro Granaries Co-op (Demo)",
            party_type="CONSIGNOR",
            gstin="99DEMOD3456J1Z1",
            contact_person="Harpreet Gill (Demo)",
            contact_email="movement@demo-agro.local",
            contact_phone="+91-90000-11104",
            city="New Delhi",
            credit_tier="STANDARD",
        ),
        Party(
            party_code="PTY-DEMO-05",
            name="Western Maritime Container Lines (Demo)",
            party_type="BOTH",
            gstin="99DEMOE7890K1Z4",
            contact_person="Farhan Merchant (Demo)",
            contact_email="icd.ops@demo-maritime.local",
            contact_phone="+91-90000-11105",
            city="Navi Mumbai",
            credit_tier="PREPAID",
        ),
    ]
    db.add_all(parties)
    db.flush()
    p_map = {p.party_code: p for p in parties}

    commodities = [
        Commodity(
            code="COAL-THM",
            name="Thermal Coal (Steam)",
            category="ENERGY",
            tariff_class="145",
            standard_rate_per_tonne_km=1.65,
            loading_norm_tonnes_per_wagon=62.0,
            hazardous=False,
        ),
        Commodity(
            code="IRON-ORE",
            name="Iron Ore Fines",
            category="BULK_MINERAL",
            tariff_class="160",
            standard_rate_per_tonne_km=1.82,
            loading_norm_tonnes_per_wagon=64.0,
            hazardous=False,
        ),
        Commodity(
            code="CEM-BAG",
            name="Bagged Portland Cement",
            category="INDUSTRIAL",
            tariff_class="135",
            standard_rate_per_tonne_km=1.48,
            loading_norm_tonnes_per_wagon=58.0,
            hazardous=False,
        ),
        Commodity(
            code="FOOD-WHT",
            name="Foodgrains (Bagged Wheat)",
            category="AGRICULTURE",
            tariff_class="110",
            standard_rate_per_tonne_km=1.18,
            loading_norm_tonnes_per_wagon=56.0,
            hazardous=False,
        ),
        Commodity(
            code="CONT-EXIM",
            name="EXIM ISO Containers",
            category="CONTAINER",
            tariff_class="130",
            standard_rate_per_tonne_km=1.40,
            loading_norm_tonnes_per_wagon=48.0,
            hazardous=False,
        ),
        Commodity(
            code="POL-HSD",
            name="High-Speed Diesel (POL)",
            category="PETROLEUM",
            tariff_class="175",
            standard_rate_per_tonne_km=2.05,
            loading_norm_tonnes_per_wagon=54.0,
            hazardous=True,
        ),
    ]
    db.add_all(commodities)
    db.flush()
    c_map = {c.code: c for c in commodities}

    users = []
    for meta in DEMO_USERS_META:
        users.append(
            User(
                username=meta["username"],
                email=meta["email"],
                full_name=meta["full_name"],
                role=meta["role"],
                hashed_password=hash_password(meta["password"]),
                party_id=p_map["PTY-DEMO-01"].id
                if meta["role"] == UserRole.CUSTOMER_VIEWER.value
                else None,
                assigned_terminal_id=t_map["NGP-GS"].id
                if meta["role"] == UserRole.YARD_MASTER.value
                else None,
                is_active=True,
            )
        )
    db.add_all(users)
    db.flush()
    u_map = {u.username: u for u in users}

    rakes = [
        Rake(
            rake_number="RK-DEMO-2601",
            traction_type="ELECTRIC",
            loco_number="WAG9-DEMO-31042",
            status="IN_TRANSIT",
            origin_terminal_id=t_map["BSP-SDG"].id,
            destination_terminal_id=t_map["DDU-GS"].id,
            current_terminal_id=t_map["NGP-GS"].id,
            target_wagon_count=42,
            scheduled_departure=now - timedelta(hours=18),
            actual_departure=now - timedelta(hours=17),
            eta=now + timedelta(hours=8),
        ),
        Rake(
            rake_number="RK-DEMO-2602",
            traction_type="ELECTRIC",
            loco_number="WAG12-DEMO-60018",
            status="LOADING",
            origin_terminal_id=t_map["JNPT-SDG"].id,
            destination_terminal_id=t_map["TKD-ICD"].id,
            current_terminal_id=t_map["JNPT-SDG"].id,
            target_wagon_count=45,
            scheduled_departure=now + timedelta(hours=4),
            eta=now + timedelta(hours=36),
        ),
        Rake(
            rake_number="RK-DEMO-2603",
            traction_type="DIESEL",
            loco_number="WDG4G-DEMO-49105",
            status="ARRIVED",
            origin_terminal_id=t_map["VSKP-SDG"].id,
            destination_terminal_id=t_map["BSP-SDG"].id,
            current_terminal_id=t_map["BSP-SDG"].id,
            target_wagon_count=40,
            scheduled_departure=now - timedelta(hours=30),
            actual_departure=now - timedelta(hours=29),
            eta=now - timedelta(hours=2),
            actual_arrival=now - timedelta(hours=1),
        ),
        Rake(
            rake_number="RK-DEMO-2604",
            traction_type="ELECTRIC",
            loco_number="WAG9-DEMO-32811",
            status="FORMING",
            origin_terminal_id=t_map["NGP-GS"].id,
            destination_terminal_id=t_map["HWH-GS"].id,
            current_terminal_id=t_map["NGP-GS"].id,
            target_wagon_count=42,
            scheduled_departure=now + timedelta(hours=9),
            eta=now + timedelta(hours=34),
        ),
        Rake(
            rake_number="RK-DEMO-2605",
            traction_type="ELECTRIC",
            loco_number="WAG7-DEMO-27540",
            status="RELEASED",
            origin_terminal_id=t_map["TKD-ICD"].id,
            destination_terminal_id=t_map["HWH-GS"].id,
            current_terminal_id=t_map["HWH-GS"].id,
            target_wagon_count=42,
            scheduled_departure=now - timedelta(days=3),
            actual_departure=now - timedelta(days=3, hours=-1),
            eta=now - timedelta(days=1, hours=12),
            actual_arrival=now - timedelta(days=1, hours=10),
        ),
    ]
    # Note: fix status of RK-DEMO-2602 to LOADED so rake transitions stay valid
    rakes[1].status = "LOADED"
    db.add_all(rakes)
    db.flush()
    r_map = {r.rake_number: r for r in rakes}

    # Seed 28 demo wagons across types and statuses
    wagons = []
    wagon_specs = [
        ("DEMO-BOXN-1001", "BOXN", 22.4, 61.6, "IN_TRANSIT", "NGP-GS", "RK-DEMO-2601"),
        ("DEMO-BOXN-1002", "BOXN", 22.4, 61.6, "IN_TRANSIT", "NGP-GS", "RK-DEMO-2601"),
        ("DEMO-BOXN-1003", "BOXN", 22.4, 61.6, "IN_TRANSIT", "NGP-GS", "RK-DEMO-2601"),
        ("DEMO-BOXN-1004", "BOXN", 22.4, 61.6, "IN_TRANSIT", "NGP-GS", "RK-DEMO-2601"),
        ("DEMO-BLC-2001", "BLC", 19.8, 61.0, "LOADING", "JNPT-SDG", "RK-DEMO-2602"),
        ("DEMO-BLC-2002", "BLC", 19.8, 61.0, "LOADING", "JNPT-SDG", "RK-DEMO-2602"),
        ("DEMO-BLC-2003", "BLC", 19.8, 61.0, "LOADING", "JNPT-SDG", "RK-DEMO-2602"),
        ("DEMO-BOXN-1010", "BOXN", 22.5, 62.0, "UNLOADING", "BSP-SDG", "RK-DEMO-2603"),
        ("DEMO-BOXN-1011", "BOXN", 22.5, 62.0, "UNLOADING", "BSP-SDG", "RK-DEMO-2603"),
        ("DEMO-BCN-3001", "BCN", 24.1, 58.2, "ALLOCATED", "NGP-GS", "RK-DEMO-2604"),
        ("DEMO-BCN-3002", "BCN", 24.1, 58.2, "ALLOCATED", "NGP-GS", "RK-DEMO-2604"),
        ("DEMO-BCNA-3010", "BCNA", 23.6, 59.0, "AVAILABLE", "NGP-GS", None),
        ("DEMO-BCNA-3011", "BCNA", 23.6, 59.0, "AVAILABLE", "NGP-GS", None),
        ("DEMO-BCNA-3012", "BCNA", 23.6, 59.0, "AVAILABLE", "DDU-GS", None),
        ("DEMO-BOXN-1020", "BOXN", 22.4, 61.6, "AVAILABLE", "BSP-SDG", None),
        ("DEMO-BOXN-1021", "BOXN", 22.4, 61.6, "AVAILABLE", "BSP-SDG", None),
        ("DEMO-BOXN-1022", "BOXN", 22.4, 61.6, "AVAILABLE", "VSKP-SDG", None),
        ("DEMO-BTPN-4001", "BTPN", 26.2, 54.5, "AVAILABLE", "JNPT-SDG", None),
        ("DEMO-BTPN-4002", "BTPN", 26.2, 54.5, "AVAILABLE", "TKD-ICD", None),
        ("DEMO-BRN-5001", "BRN", 23.0, 60.0, "AVAILABLE", "HWH-GS", None),
        ("DEMO-BLC-2010", "BLC", 19.8, 61.0, "AVAILABLE", "TKD-ICD", None),
        ("DEMO-BOXN-9001", "BOXN", 22.4, 61.6, "SICK_LINE", "NGP-GS", None),
        ("DEMO-BCN-9002", "BCN", 24.1, 58.2, "SICK_LINE", "BSP-SDG", None),
        ("DEMO-BTPN-9003", "BTPN", 26.2, 54.5, "SICK_LINE", "DDU-GS", None),
    ]
    for idx, (w_num, w_type, tare, cap, w_stat, term_code, rake_num) in enumerate(wagon_specs):
        wagons.append(
            Wagon(
                wagon_number=w_num,
                wagon_type=w_type,
                tare_tonnes=tare,
                carrying_capacity_tonnes=cap,
                status=w_stat,
                current_terminal_id=t_map[term_code].id,
                assigned_rake_id=r_map[rake_num].id if rake_num else None,
                fitness_valid_until=date.today() + timedelta(days=120 + idx * 5),
                remarks=(
                    "TXR brake block inspection pending"
                    if w_stat == "SICK_LINE"
                    else "Fit for service (Demo)"
                ),
            )
        )
    db.add_all(wagons)
    db.flush()

    consignments_data: list[dict[str, Any]] = [
        {
            "rr_number": "RR-DEMO-26001",
            "consignor": "PTY-DEMO-01",
            "consignee": "PTY-DEMO-02",
            "origin": "BSP-SDG",
            "dest": "DDU-GS",
            "commodity": "COAL-THM",
            "rake": "RK-DEMO-2601",
            "wagons": 42,
            "weight": 2580.0,
            "dist": 685.0,
            "priority": "ESSENTIAL",
            "status": "IN_TRANSIT",
            "delay_reason": "PATH_CONGESTION",
            "delay_min": 95,
            "booked_offset_h": -24,
            "eta_offset_h": 8,
            "delivered_offset_h": None,
            "remarks": "Priority thermal coal movement for power generation (Demo)",
        },
        {
            "rr_number": "RR-DEMO-26002",
            "consignor": "PTY-DEMO-05",
            "consignee": "PTY-DEMO-04",
            "origin": "JNPT-SDG",
            "dest": "TKD-ICD",
            "commodity": "CONT-EXIM",
            "rake": "RK-DEMO-2602",
            "wagons": 45,
            "weight": 2120.0,
            "dist": 1380.0,
            "priority": "PRIORITY",
            "status": "LOADING",
            "delay_reason": "WEIGHBRIDGE_DELAY",
            "delay_min": 40,
            "booked_offset_h": -10,
            "eta_offset_h": 36,
            "delivered_offset_h": None,
            "remarks": "Double-stack container rake loading on Bay 3 (Demo)",
        },
        {
            "rr_number": "RR-DEMO-26003",
            "consignor": "PTY-DEMO-01",
            "consignee": "PTY-DEMO-01",
            "origin": "VSKP-SDG",
            "dest": "BSP-SDG",
            "commodity": "IRON-ORE",
            "rake": "RK-DEMO-2603",
            "wagons": 40,
            "weight": 2520.0,
            "dist": 590.0,
            "priority": "STANDARD",
            "status": "UNLOADING",
            "delay_reason": "TIPPLER_CRANE_FAILURE",
            "delay_min": 130,
            "booked_offset_h": -38,
            "eta_offset_h": -2,
            "delivered_offset_h": None,
            "remarks": "Tippler bay 2 under preventive check; partial unloading active (Demo)",
        },
        {
            "rr_number": "RR-DEMO-26004",
            "consignor": "PTY-DEMO-03",
            "consignee": "PTY-DEMO-02",
            "origin": "NGP-GS",
            "dest": "HWH-GS",
            "commodity": "CEM-BAG",
            "rake": "RK-DEMO-2604",
            "wagons": 42,
            "weight": 2410.0,
            "dist": 1120.0,
            "priority": "STANDARD",
            "status": "ALLOTTED",
            "delay_reason": None,
            "delay_min": 0,
            "booked_offset_h": -5,
            "eta_offset_h": 34,
            "delivered_offset_h": None,
            "remarks": "BCN covered rake allotted for bagged cement dispatch (Demo)",
        },
        {
            "rr_number": "RR-DEMO-26005",
            "consignor": "PTY-DEMO-04",
            "consignee": "PTY-DEMO-03",
            "origin": "TKD-ICD",
            "dest": "HWH-GS",
            "commodity": "FOOD-WHT",
            "rake": "RK-DEMO-2605",
            "wagons": 42,
            "weight": 2340.0,
            "dist": 1445.0,
            "priority": "ESSENTIAL",
            "status": "DELIVERED",
            "delay_reason": None,
            "delay_min": 25,
            "booked_offset_h": -84,
            "eta_offset_h": -36,
            "delivered_offset_h": -34,
            "remarks": "Delivered cleanly within free-time unloading window (Demo)",
        },
        {
            "rr_number": "RR-DEMO-26006",
            "consignor": "PTY-DEMO-03",
            "consignee": "PTY-DEMO-01",
            "origin": "DDU-GS",
            "dest": "NGP-GS",
            "commodity": "POL-HSD",
            "rake": None,
            "wagons": 38,
            "weight": 2050.0,
            "dist": 810.0,
            "priority": "PRIORITY",
            "status": "DETAINED",
            "delay_reason": "LOCO_SHORTAGE",
            "delay_min": 215,
            "booked_offset_h": -28,
            "eta_offset_h": 14,
            "delivered_offset_h": None,
            "remarks": "Awaiting relief electric loco allocation at yard (Demo)",
        },
        {
            "rr_number": "RR-DEMO-26007",
            "consignor": "PTY-DEMO-04",
            "consignee": "PTY-DEMO-05",
            "origin": "DDU-GS",
            "dest": "JNPT-SDG",
            "commodity": "FOOD-WHT",
            "rake": None,
            "wagons": 40,
            "weight": 2200.0,
            "dist": 1520.0,
            "priority": "STANDARD",
            "status": "BOOKED",
            "delay_reason": None,
            "delay_min": 0,
            "booked_offset_h": -2,
            "eta_offset_h": 54,
            "delivered_offset_h": None,
            "remarks": "Fresh indent awaiting rake allotment (Demo)",
        },
        {
            "rr_number": "RR-DEMO-26008",
            "consignor": "PTY-DEMO-01",
            "consignee": "PTY-DEMO-03",
            "origin": "BSP-SDG",
            "dest": "NGP-GS",
            "commodity": "COAL-THM",
            "rake": "RK-DEMO-2605",
            "wagons": 42,
            "weight": 2590.0,
            "dist": 415.0,
            "priority": "STANDARD",
            "status": "DELIVERED",
            "delay_reason": "WEATHER_CAUTION_ORDER",
            "delay_min": 75,
            "booked_offset_h": -120,
            "eta_offset_h": -96,
            "delivered_offset_h": -95,
            "remarks": "Monsoon speed restriction incurred 75m transit delay (Demo)",
        },
    ]

    for item in consignments_data:
        comm = c_map[item["commodity"]]
        freight = round(item["weight"] * item["dist"] * comm.standard_rate_per_tonne_km, 2)
        c_obj = Consignment(
            rr_number=item["rr_number"],
            consignor_id=p_map[item["consignor"]].id,
            consignee_id=p_map[item["consignee"]].id,
            origin_terminal_id=t_map[item["origin"]].id,
            destination_terminal_id=t_map[item["dest"]].id,
            commodity_id=comm.id,
            rake_id=r_map[item["rake"]].id if item["rake"] else None,
            wagon_count_requested=item["wagons"],
            weight_tonnes=item["weight"],
            distance_km=item["dist"],
            freight_amount_inr=freight,
            priority=item["priority"],
            status=item["status"],
            delay_reason_code=item["delay_reason"],
            total_delay_minutes=item["delay_min"],
            booked_at=now + timedelta(hours=item["booked_offset_h"]),
            expected_delivery_at=now + timedelta(hours=item["eta_offset_h"]),
            delivered_at=(
                now + timedelta(hours=item["delivered_offset_h"])
                if item["delivered_offset_h"] is not None
                else None
            ),
            remarks=item["remarks"],
            is_demo_data=True,
            created_by_id=u_map["comm_demo"].id,
        )
        db.add(c_obj)
        db.flush()

        # Initial booking event
        db.add(
            OperationalEvent(
                consignment_id=c_obj.id,
                rake_id=c_obj.rake_id,
                terminal_id=c_obj.origin_terminal_id,
                event_type="BOOKING_CREATED",
                remarks=f"Consignment {c_obj.rr_number} booked (Demo)",
                recorded_by_id=u_map["comm_demo"].id,
                occurred_at=c_obj.booked_at,
            )
        )
        if item["delay_reason"]:
            db.add(
                OperationalEvent(
                    consignment_id=c_obj.id,
                    rake_id=c_obj.rake_id,
                    terminal_id=c_obj.origin_terminal_id,
                    event_type="DETENTION_RECORDED"
                    if item["status"] == "DETAINED"
                    else "TRANSIT_CHECKPOINT",
                    delay_reason_code=item["delay_reason"],
                    delay_minutes=item["delay_min"],
                    location_note=f"Near {item['origin']} corridor",
                    remarks=item["remarks"],
                    recorded_by_id=u_map["ctrl_demo"].id,
                    occurred_at=c_obj.booked_at + timedelta(hours=3),
                )
            )

    db.add(
        AuditLog(
            actor_id=u_map["admin_demo"].id,
            actor_username="admin_demo",
            actor_role=UserRole.ADMIN.value,
            action="DEMO_DATA_SEEDED",
            entity_type="SYSTEM",
            entity_id="seed-init",
            summary=(
                "Initialized synthetic demo freight dataset "
                "(7 terminals, 5 parties, 8 consignments, 24 wagons)."
            ),
            ip_address="127.0.0.1",
        )
    )
    db.commit()
    seed_master_catalogue(db)
