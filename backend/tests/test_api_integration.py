from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_health_and_mock_fois_disclaimer(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["connected_to_fois"] is False

    headers = auth_headers(client, "ctrl_demo", "DemoCtrl!2026")
    telemetry = client.get("/api/v1/telemetry/mock-rake/RK-DEMO-2601", headers=headers)
    assert telemetry.status_code == 200
    assert telemetry.json()["is_live_fois"] is False
    assert telemetry.json()["source"] == "MOCK_DEMO_ADAPTER"


def test_create_consignment_and_document_upload_download_lifecycle(client: TestClient) -> None:
    headers = auth_headers(client, "comm_demo", "DemoComm!2026")
    create_resp = client.post(
        "/api/v1/consignments",
        headers=headers,
        json={
            "consignor_id": 1,
            "consignee_id": 2,
            "origin_terminal_id": 1,
            "destination_terminal_id": 2,
            "commodity_id": 1,
            "wagon_count_requested": 42,
            "weight_tonnes": 2500.0,
            "distance_km": 720.0,
            "priority": "PRIORITY",
            "remarks": "Integration test booking",
        },
    )
    assert create_resp.status_code == 201, create_resp.text
    created = create_resp.json()
    assert created["status"] == "BOOKED"
    assert created["freight_amount_inr"] > 0

    # Upload document metadata + file
    upload_resp = client.post(
        f"/api/v1/consignments/{created['id']}/documents",
        headers=headers,
        data={
            "doc_type": "FORWARDING_NOTE",
            "title": "Test Forwarding Note",
            "visibility": "PUBLIC_PARTY",
        },
        files={"file": ("forwarding.txt", b"Demo forwarding note content", "text/plain")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    doc_id = upload_resp.json()["id"]

    dl_resp = client.get(f"/api/v1/documents/{doc_id}/download", headers=headers)
    assert dl_resp.status_code == 200
    assert dl_resp.content == b"Demo forwarding note content"


def test_bulk_imports_and_csv_pdf_reports(client: TestClient) -> None:
    headers = auth_headers(client, "admin_demo", "DemoAdmin!2026")

    # Download sample CSV template and re-upload it
    tmpl = client.get("/api/v1/imports/templates/consignments.csv")
    assert tmpl.status_code == 200
    imp_csv = client.post(
        "/api/v1/imports/consignments-csv",
        headers=headers,
        files={"file": ("consignments.csv", tmpl.content, "text/csv")},
    )
    assert imp_csv.status_code == 200
    assert imp_csv.json()["imported_count"] == 2
    assert imp_csv.json()["skipped_count"] == 0

    # Download sample JSON wagon template and re-upload it
    w_tmpl = client.get("/api/v1/imports/templates/wagons.json")
    assert w_tmpl.status_code == 200
    imp_json = client.post(
        "/api/v1/imports/wagons-json",
        headers=headers,
        files={"file": ("wagons.json", w_tmpl.content, "application/json")},
    )
    assert imp_json.status_code == 200
    assert imp_json.json()["imported_count"] == 2

    # Export CSV & PDF reports
    csv_report = client.get("/api/v1/reports/consignments.csv", headers=headers)
    assert csv_report.status_code == 200
    assert "RR-DEMO-99001" in csv_report.text

    pdf_report = client.get("/api/v1/reports/freight-summary.pdf", headers=headers)
    assert pdf_report.status_code == 200
    assert pdf_report.content.startswith(b"%PDF")
