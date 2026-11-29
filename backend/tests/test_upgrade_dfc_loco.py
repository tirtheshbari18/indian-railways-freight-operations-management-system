from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_locomotive_and_wagon_catalogues_seeded(client: TestClient) -> None:
    headers = auth_headers(client, "ctrl_demo", "DemoCtrl!2026")

    classes = client.get("/api/v1/locomotive-classes", headers=headers).json()
    class_codes = {c["class_code"] for c in classes}
    for required in ["WAG-12B", "WAG-9HH", "WAG-7", "WAG-1", "WDG-6G", "WDG-5", "WDS-6"]:
        assert required in class_codes

    wagon_types = client.get("/api/v1/wagon-types", headers=headers).json()
    wt_codes = {w["type_code"] for w in wagon_types}
    for required in ["BOXN", "BOXNHL", "BCN", "BCNHL", "BOBRN", "BLCS", "BTPN", "BTPGLN", "BCACBM"]:
        assert required in wt_codes


def test_dfc_allocation_rejects_retired_shunting_and_non_dfc_locos(client: TestClient) -> None:
    headers = auth_headers(client, "ctrl_demo", "DemoCtrl!2026")
    locos = client.get("/api/v1/locomotives", headers=headers).json()
    corridors = {c["code"]: c for c in client.get("/api/v1/dfc/corridors", headers=headers).json()}
    stations = {
        s["station_code"]: s for s in client.get("/api/v1/dfc/stations", headers=headers).json()
    }
    commodities = {c["code"]: c for c in client.get("/api/v1/commodities", headers=headers).json()}

    edfc = corridors["EDFC"]
    proposed = corridors["EDFC-PROPOSED"]
    origin = stations["N-DDU"]
    dest = stations["N-CNB"]
    coal = commodities["COAL-THM"]

    wag1 = next(loc for loc in locos if loc["loco_class"]["class_code"] == "WAG-1")
    wds6 = next(loc for loc in locos if loc["loco_class"]["class_code"] == "WDS-6")
    wag7 = next(loc for loc in locos if loc["loco_class"]["class_code"] == "WAG-7")
    wag12 = next(loc for loc in locos if loc["loco_class"]["class_code"] == "WAG-12B")

    # 1. Retired WAG-1 rejected
    r1 = client.post(
        "/api/v1/formations/validate",
        headers=headers,
        json={
            "lead_locomotive_id": wag1["id"],
            "corridor_id": edfc["id"],
            "origin_station_id": origin["id"],
            "destination_station_id": dest["id"],
            "commodity_id": coal["id"],
            "wagons": [{"wagon_type_code": "BOXN", "cargo_tonnes": 55.0} for _ in range(10)],
        },
    ).json()
    assert r1["is_valid"] is False
    assert any(
        "historical retired" in err.lower() or "preserved" in err.lower() for err in r1["errors"]
    )

    # 2. Shunting WDS-6 rejected on mainline DFC
    r2 = client.post(
        "/api/v1/formations/validate",
        headers=headers,
        json={
            "lead_locomotive_id": wds6["id"],
            "corridor_id": edfc["id"],
            "origin_station_id": origin["id"],
            "destination_station_id": dest["id"],
            "commodity_id": coal["id"],
            "wagons": [{"wagon_type_code": "BOXN", "cargo_tonnes": 55.0} for _ in range(10)],
        },
    ).json()
    assert r2["is_valid"] is False
    assert any("SHUNTING" in err for err in r2["errors"])

    # 3. Non-DFC WAG-7 rejected on EDFC
    r3 = client.post(
        "/api/v1/formations/validate",
        headers=headers,
        json={
            "lead_locomotive_id": wag7["id"],
            "corridor_id": edfc["id"],
            "origin_station_id": origin["id"],
            "destination_station_id": dest["id"],
            "commodity_id": coal["id"],
            "wagons": [{"wagon_type_code": "BOXN", "cargo_tonnes": 55.0} for _ in range(20)],
        },
    ).json()
    assert r3["is_valid"] is False
    assert any("NOT authorized" in err for err in r3["errors"])

    # 4. Proposed corridor rejected
    r4 = client.post(
        "/api/v1/formations/validate",
        headers=headers,
        json={
            "lead_locomotive_id": wag12["id"],
            "corridor_id": proposed["id"],
            "origin_station_id": stations["P-GMO"]["id"],
            "destination_station_id": stations["P-DNK"]["id"],
            "commodity_id": coal["id"],
            "wagons": [{"wagon_type_code": "BOXNHL", "cargo_tonnes": 65.0} for _ in range(20)],
        },
    ).json()
    assert r4["is_valid"] is False
    assert any("PROPOSED" in err for err in r4["errors"])


def test_wagon_payload_and_tank_mixing_rules(client: TestClient) -> None:
    headers = auth_headers(client, "ctrl_demo", "DemoCtrl!2026")
    locos = client.get("/api/v1/locomotives", headers=headers).json()
    corridors = {c["code"]: c for c in client.get("/api/v1/dfc/corridors", headers=headers).json()}
    stations = {
        s["station_code"]: s for s in client.get("/api/v1/dfc/stations", headers=headers).json()
    }
    commodities = {c["code"]: c for c in client.get("/api/v1/commodities", headers=headers).json()}
    wag12 = next(loc for loc in locos if loc["loco_class"]["class_code"] == "WAG-12B")

    # Overload BOXN + mix tank wagon BTPN with coal
    res = client.post(
        "/api/v1/formations/validate",
        headers=headers,
        json={
            "lead_locomotive_id": wag12["id"],
            "corridor_id": corridors["EDFC"]["id"],
            "origin_station_id": stations["N-DDU"]["id"],
            "destination_station_id": stations["N-CNB"]["id"],
            "commodity_id": commodities["COAL-THM"]["id"],
            "wagons": [
                {"wagon_type_code": "BOXN", "cargo_tonnes": 95.0},
                {"wagon_type_code": "BTPN", "cargo_tonnes": 40.0},
            ],
        },
    ).json()
    assert res["is_valid"] is False
    assert any("exceeds RDSO permissible payload" in e for e in res["errors"])
    assert any("Tank/hazmat wagons cannot be mixed" in e for e in res["errors"])


def test_create_freight_train_and_dispatcher_lifecycle(client: TestClient) -> None:
    headers = auth_headers(client, "ctrl_demo", "DemoCtrl!2026")
    locos = client.get("/api/v1/locomotives", headers=headers).json()
    corridors = {c["code"]: c for c in client.get("/api/v1/dfc/corridors", headers=headers).json()}
    stations = {
        s["station_code"]: s for s in client.get("/api/v1/dfc/stations", headers=headers).json()
    }
    commodities = {c["code"]: c for c in client.get("/api/v1/commodities", headers=headers).json()}
    wag12 = next(loc for loc in locos if loc["loco_class"]["class_code"] == "WAG-12B")

    create_resp = client.post(
        "/api/v1/freight-trains",
        headers=headers,
        json={
            "train_name": "EDFC Heavy Coal Test (Sim)",
            "commodity_id": commodities["COAL-THM"]["id"],
            "corridor_id": corridors["EDFC"]["id"],
            "origin_station_id": stations["N-SEB"]["id"],
            "destination_station_id": stations["N-DDU"]["id"],
            "lead_locomotive_id": wag12["id"],
            "rake_preset_code": "BOXNHL_58_HEAVY",
            "wagons": [{"wagon_type_code": "BOXNHL", "cargo_tonnes": 68.0} for _ in range(40)],
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    train = create_resp.json()
    assert train["status"] == "PLANNED"
    assert train["wagon_count"] == 40
    assert train["available_hp"] == 12000

    # Dispatch -> DEPART -> ADVANCE_SECTION -> LOOP_ENTRY -> INTERCHANGE_HANDOVER -> ARRIVE
    for action, expected_status in [
        ("DEPART", "DEPARTED"),
        ("ADVANCE_SECTION", "RUNNING"),
        ("LOOP_ENTRY", "STOPPED"),
        ("INTERCHANGE_HANDOVER", "STOPPED"),
        ("ARRIVE", "ARRIVED"),
    ]:
        d_resp = client.post(
            f"/api/v1/freight-trains/{train['id']}/dispatch",
            headers=headers,
            json={"action": action, "speed_kmph": 75.0, "notes": f"Test {action}"},
        )
        assert d_resp.status_code == 200, d_resp.text
        assert d_resp.json()["status"] == expected_status
