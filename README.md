# Indian Railways Freight & Dedicated Freight Corridor (DFC) Operations Management System

A comprehensive full-stack **Freight & Dedicated Freight Corridor Operations Management System** built with **React + TypeScript + Vite + Tailwind CSS + Leaflet** and **Python FastAPI + SQLAlchemy + Alembic + PostgreSQL/SQLite**.

> **IMPORTANT DISCLAIMER:** This application is a **demonstration prototype**. It is **NOT** connected to Indian Railways FOIS, ICMS, TMS, CRIS APIs, or RailTel networks. All train tracking and dispatch actions operate in a clearly labelled **Simulation Mode**, and individual rolling-stock units, terminals, and customer parties are synthetic demo data (`*DEMO*` / `*-SIM-*`). Publicly available Indian Railways / RDSO / DFCCIL technical specifications are labelled with their provenance.

---

## Key Modules & Features

1. **Locomotive Management & Master Roster (`/locomotives`)**
   - Covers Electric (`WAG-12B`, `WAG-9`, `WAG-9H`, `WAG-9HH`, `WAG-11`, `WAG-7`, `WAG-5/5A/5HA`, `WAG-6`, and historical retired `WAG-1`..`WAG-4`), Diesel (`WDG-4`, `WDG-4D`, `WDG-5`, `WDG-4G`, `WDG-6G`, `WDG-3A`, historical `WDG-2`), Mixed-Duty (`WDM-2`, `WDM-3A`, `WDM-3D`), and Yard Shunters (`WDS-4`, `WDS-6`).
   - Enforces DFC compatibility, traction/signalling authorization, axle-load limits, maintenance logs, and separates retired/preserved units from active operational locomotives.
2. **Complete RDSO Freight Wagon Catalogue & Register (`/wagons-master`, `/fleet`)**
   - 6 categories covering Open (`BOX`, `BOXN`, `BOXNHS`, `BOXNHA`, `BOXNHL`, `BOXNEL`, `BOXNLW`, `BOXNCR`, `BOST`, `BOSTHS`, `BOY`, `BOYN`, `BKCX`), Covered (`BCN`, `BCNA`, `BCNAHS`, `BCNHL`, `BCXN`, `BCX`, `BCFC`, `BCFCM`, `BCCN`, `NMG`), Hopper (`BOBR`, `BOBRN`, `BOBRNHS`, `BOBYN`, `BOBYNHS`, `BOBSN`, `BOBS`, `BOB`, `BOBC`, `BOBX`, `BOBY`, `BOBRNAL`), Flat (`BRN`, `BRNA`, `BRNAHS`, `BRNM1`, `BFNS`, `BFNS22.9`, `BFNSM22.9`, `BFK`, `BFKI`, `BFNV`, `BFR`, `BRH`, `BRS`, `BLC`, `BLCS`, `BLLC`, `BLCA`, `BLCB`, `BLCSA`, `BLCSB`, `DBKM`), Tank (`BTPN`, `BTFLN`, `BTFLNM1`, `BTPGLN`, `BTPH`, `BTAP`, `BTAL`, `BTALNM`, `BTCS`, `BCCW`), and Specialised (`BCACM`, `BCACBM`, `BFKN`, `BVZC`, `MIL-FLAT`, `RAIL-CAR`).
3. **Interactive Rake Formation Builder (`/rake-builder`)**
   - Approved presets (`BOXN 59`, `BOXNHL 58`, `BCN 42`, `BOBRN 58`, `BLCS 45`, `BTPN 48`, `BCACBM 25`), single/double-headed/banked/MU locomotive selection, individual wagon consist reordering, and real-time engineering validation (`POST /api/v1/formations/validate`) checking payload limits, axle loads, loop-line length, brake continuity, horsepower vs. ruling gradient, and tank/hazmat mixing rules.
4. **Dedicated Freight Corridor Network Operations (`/dfc-network`)**
   - Separate interactive Leaflet operational maps for **Western DFC** (JNPT – Vaitarna – Surat – Vadodara – Ahmedabad/Sanand – Palanpur – Iqbalgarh – Rewari – Dadri) and **Eastern DFC** (Ludhiana/Sahnewal – Ambala – Khurja – Aligarh – Kanpur – Prayagraj – Pt. DDU – Sonnagar), plus a toggleable **Proposed Planning Layer** (Sonnagar – Gomoh – Dankuni) kept strictly non-operational.
5. **16 Freight Commodity Services, Live Dispatcher & Scheduling (`/tracking`, `/scheduling`)**
   - Covers Coal, Iron Ore, Cement, Food Grains, Fertiliser, Petroleum, LPG, Steel, Containers, Automobiles, Chemicals, Minerals, Fly Ash, Machinery, Military, and Ballast.
   - Live dispatcher controls for Depart, Advance Block Section, Loop Entry, Crossing Hold, Overtake, Detention, DFCCIL–IR Interchange Handover, Arrival, and Completion.
6. **Consignment Booking, RBAC Privacy, Documents, Imports & Reports (`/consignments`, `/analytics`, `/imports-reports`, `/audit-logs`, `/admin/users`)**
   - Preserved booking workflow, field-level commercial/GSTIN masking by role, customer party scoping, document upload/download with SHA-256 checksums, CSV/JSON bulk imports, ReportLab PDF reports, CSV exports, and dark/light theme support.

---

## Demo Login Credentials (RBAC Roles)

> **Note:** These are **synthetic prototype accounts** seeded automatically when `AUTO_SEED_DEMO_DATA=true` and `ENVIRONMENT` is not `production`.

| Role | Username (Login ID) | Password | Access & Data Privacy Scope |
| :--- | :--- | :--- | :--- |
| **ADMIN** | `admin_demo` | `DemoAdmin!2026` | Full administrative access, user/role management, unmasked commercial data & audit logs |
| **OPERATIONS_CONTROLLER** | `ctrl_demo` | `DemoCtrl!2026` | Freight bookings, rake allotments, DFC train builder & dispatcher (commercial PII masked) |
| **YARD_MASTER** | `yard_demo` | `DemoYard!2026` | Terminal wagons, rake formation, TXR sick-line markings & loading/unloading events |
| **COMMERCIAL_CLERK** | `comm_demo` | `DemoComm!2026` | Full booking, freight tariff, party GSTIN/contact access, documents & CSV/PDF reports |
| **AUDITOR** | `audit_demo` | `DemoAudit!2026` | Read-only inspection of operations, unmasked commercial data, analytics & audit logs |
| **CUSTOMER_VIEWER** | `cust_demo` | `DemoCust!2026` | External party view: strictly scoped to consignments for `PTY-DEMO-01` (Demo Steelworks) |

---

## Database Migrations & Architecture
- `alembic/versions/0001_initial_schema.py`: Core users, terminals, parties, commodities, wagons, rakes, consignments, events, documents, audit logs.
- `alembic/versions/0002_dfc_loco_wagon_upgrade.py`: `locomotive_classes`, `locomotives`, `locomotive_maintenance_logs`, `wagon_types`, `dfc_corridors`, `dfc_stations`, `track_sections`, `freight_trains`, `train_formation_items`, `train_movements`, and additive `wagons` columns.

---

## Setup & Run Instructions (Windows PowerShell)

### Local Quick-Start (SQLite Demo DB)
1. **Backend (Terminal 1):**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --prefer-binary -r requirements-dev.txt
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
2. **Frontend (Terminal 2):**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
3. Open `http://localhost:5173` and select any RBAC demo account on the login screen (e.g., `admin_demo` / `DemoAdmin!2026` or `ctrl_demo` / `DemoCtrl!2026`).

### Docker Compose (PostgreSQL 16 + FastAPI + Nginx)
```powershell
docker compose up --build
```

### Vercel Multi-Service Deployment (`frontend` + `backend`)
The repository includes root `vercel.json` (using Vercel Services mode) and `frontend/vercel.json`:
1. Import the GitHub repository in Vercel (leave Root Directory as `./`).
2. `vercel.json` configures two services:
   - `frontend` (`root: "frontend"`, `framework: "vite"`) — public on `/(.*)`
   - `backend` (`root: "backend"`, `framework: "fastapi"`, `entrypoint: "main:app"`) — public on `/api/(.*)`, `/health`, `/docs`, and `/openapi.json`
3. By default on Vercel, `backend/app/core/config.py` uses `/tmp/foms_demo.db` with auto-seeded synthetic demo data. For persistent cloud storage across cold starts, set `DATABASE_URL` (e.g., Neon/Supabase `postgresql+psycopg://...`) and `SECRET_KEY` in Vercel Project Environment Variables.
4. For local multi-service testing with Vercel CLI, run `vercel dev`.

---

## Testing, Linting & Build Verification
```powershell
cd backend
.\.venv\Scripts\python.exe -m ruff check app tests
.\.venv\Scripts\python.exe -m mypy app
.\.venv\Scripts\python.exe -m pytest -v

cd ..\frontend
npm run typecheck
npm run build
```

---

## Data Provenance & Reference Sources
- Locomotive & RDSO wagon reference baselines derived from public Indian Railways / CLW / BLW / RDSO / DFCCIL documentation (tracked in `data_provenance` / `spec_provenance` fields).
- Station coordinates and individual unit rosters are illustrative prototype records; no live FOIS/ICMS/CRIS connectivity exists.
