# Data Privacy, Access Control & Non-FOIS Disclaimer

## 1. Non-Affiliation & Simulated Data Disclaimer
This Freight Operations Management System (FOMS) is an independent **portfolio and engineering prototype** designed to demonstrate full-stack architecture, workflow modeling, role-based access control, and analytics relevant to railway freight IT systems (such as those developed by CRIS, RailTel, and RDSO).

- **Not connected to FOIS / ICMS / CRIS:** There is **no** live connection to Indian Railways FOIS (Freight Operations Information System), ICMS, TMS, or RailTel networks.
- **Synthetic Data Provenance:** All terminals (`DDU-GS`, `TKD-ICD`, `JNPT-SDG`, `NGP-GS`, `BSP-SDG`, `HWH-GS`, `VSKP-SDG`), party records (`PTY-DEMO-01`..`05`), GSTINs (`99DEMO...`), wagon numbers (`DEMO-BOXN-...`), rake IDs (`RK-DEMO-...`), RR numbers (`RR-DEMO-...`), freight tariff rates, and latitude/longitude coordinates are synthetic demo fixtures in `backend/app/db/seed.py`.
- **Mock Adapter Boundary:** External telemetry calls are routed through `backend/app/adapters/fois_adapter.py` (`MockDemoFoisAdapter`), which explicitly returns `is_live_fois: false`.

## 2. Customer & Commercial Data Protection Controls
1. **Authentication:** Password hashing uses PBKDF2-HMAC-SHA256 (`120,000` iterations with 16-byte random salt per user) and signed HS256 JWT bearer tokens (`backend/app/core/security.py`).
2. **Role-Based Access Control (RBAC):**
   - `ADMIN`: Full operational, commercial, user administration, and audit access.
   - `COMMERCIAL_CLERK`: Freight bookings, commercial tariff/GSTIN/contact visibility, document uploads, and CSV/PDF reports.
   - `OPERATIONS_CONTROLLER`: Bookings, rake allotments, dispatches, and operational delays. Commercial party PII and freight INR totals are masked.
   - `YARD_MASTER`: Terminal wagon status, TXR sick-line markings, rake formation, and loading/unloading milestones. Cannot cancel bookings and cannot view unmasked commercial charges or GSTINs.
   - `AUDITOR`: Read-only access across operations, unmasked commercial totals, analytics, and immutable audit logs.
   - `CUSTOMER_VIEWER`: Strictly scoped to consignments where `consignor_id` or `consignee_id` matches their `party_id`. Denied access to fleet registers, other customers' bookings, internal commercial documents, and audit logs.
3. **Field-Level Masking:** For non-commercial operational roles (`OPERATIONS_CONTROLLER`, `YARD_MASTER`), `freight_amount_inr` is omitted (`null`) in API responses and PDF/CSV exports, and party GSTIN/contact email/phone are masked (`serialize_consignment` & `serialize_party` in `backend/app/services/workflow.py`).
4. **Audit Logging:** Logins, failed logins, `403` permission denials, bookings, status transitions, bulk imports, report exports, and document uploads/deletions are recorded in `audit_logs`.
