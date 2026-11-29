from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_commercial_data_masked_for_yard_master_and_unmasked_for_clerk(client: TestClient) -> None:
    yard_headers = auth_headers(client, "yard_demo", "DemoYard!2026")
    resp_yard = client.get("/api/v1/consignments", headers=yard_headers)
    assert resp_yard.status_code == 200
    items_yard = resp_yard.json()
    assert len(items_yard) >= 5
    assert items_yard[0]["commercial_fields_masked"] is True
    assert items_yard[0]["freight_amount_inr"] is None
    assert items_yard[0]["consignor"]["is_masked"] is True
    assert "*" in items_yard[0]["consignor"]["gstin"]

    comm_headers = auth_headers(client, "comm_demo", "DemoComm!2026")
    resp_comm = client.get("/api/v1/consignments", headers=comm_headers)
    assert resp_comm.status_code == 200
    items_comm = resp_comm.json()
    assert items_comm[0]["commercial_fields_masked"] is False
    assert isinstance(items_comm[0]["freight_amount_inr"], float)
    assert items_comm[0]["consignor"]["is_masked"] is False


def test_customer_viewer_is_scoped_to_own_party_only(client: TestClient) -> None:
    cust_headers = auth_headers(client, "cust_demo", "DemoCust!2026")
    resp = client.get("/api/v1/consignments", headers=cust_headers)
    assert resp.status_code == 200
    consignments = resp.json()
    assert len(consignments) > 0
    for c in consignments:
        party_codes = {c["consignor"]["party_code"], c["consignee"]["party_code"]}
        assert "PTY-DEMO-01" in party_codes

    # Customer cannot access audit logs or create bookings
    assert client.get("/api/v1/audit-logs", headers=cust_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/consignments",
            headers=cust_headers,
            json={
                "consignor_id": 1,
                "consignee_id": 2,
                "origin_terminal_id": 1,
                "destination_terminal_id": 2,
                "commodity_id": 1,
                "wagon_count_requested": 40,
                "weight_tonnes": 2200,
                "distance_km": 500,
            },
        ).status_code
        == 403
    )


def test_yard_master_cannot_cancel_booking(client: TestClient) -> None:
    yard_headers = auth_headers(client, "yard_demo", "DemoYard!2026")
    consignments = client.get("/api/v1/consignments", headers=yard_headers).json()
    booked = next(c for c in consignments if c["status"] == "BOOKED")

    resp = client.post(
        f"/api/v1/consignments/{booked['id']}/transition",
        headers=yard_headers,
        json={"target_status": "CANCELLED", "remarks": "Attempted cancel"},
    )
    assert resp.status_code == 403
