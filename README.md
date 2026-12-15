# Careflow · Patient Admission Management App

A responsive patient admission management console built for the **DScribe (Unriddle Technologies Pvt Ltd) – Full Stack Developer Intern Round 1 Task**.

## Live Links

- **Live Web App (Frontend):** https://dscribe-patient-admission-app.onrender.com/
- **GitHub Repository:** https://github.com/Revanth2074/DScribe

---

## Tech Stack

- **Frontend:** React 18, Vite, Recharts, Lucide Icons, custom responsive CSS (Desktop, Tablet & Mobile)
- **Backend:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Uvicorn
- **Database:** Neon Serverless PostgreSQL (production) · SQLite (local development)
- **Hosting:** Render Static Site (Frontend) + Render Web Service (Backend)

---

## System Architecture

```mermaid
flowchart LR
    User["Hospital Staff Browser<br/>(Desktop / Tablet / Mobile)"]
    FE["Render Static Site<br/>React 18 + Vite SPA"]
    BE["Render Web Service<br/>FastAPI + Uvicorn<br/>Pydantic v2 + SQLAlchemy 2.0"]
    DB[("Neon Serverless PostgreSQL<br/>(Pooled via PgBouncer, TLS)")]

    User -- "HTTPS" --> FE
    FE -- "REST JSON API + CORS<br/>(VITE_API_BASE_URL)" --> BE
    BE -- "postgresql+psycopg<br/>pool_pre_ping=True" --> DB
```

### Request & Data Flow

1. **Client Layer (`frontend/`)**:
   - React SPA renders the dashboard, stat quick-filters, search, multi-criteria filters, sort selector, CSV export, and modals (`PatientModal` + delete confirmation).
   - Client-side validation mirrors backend rules before sending requests via `src/api.js`.
2. **API & Validation Layer (`backend/`)**:
   - FastAPI handles CORS (`ALLOWED_ORIGINS`) and exposes REST endpoints under `/api/*`.
   - Pydantic v2 (`schemas.py`) enforces strict validation (letters-only name, age `0–120`, allowed dropdown options from `constants.py`, and non-future admission date evaluated in `Asia/Kolkata` / IST) and returns field-level `422` errors.
3. **Persistence Layer (`backend/database.py`, `backend/models.py`, `backend/activity_model.py`)**:
   - SQLAlchemy ORM manages the indexed `patients` table (`ix_patients_name`, `ix_patients_ward_department_doctor`) and `patient_activities` audit table with `pool_pre_ping=True` and `pool_recycle=300` for resilient Neon serverless connections.

---

## Features

- **Admit Patient:** Modal form with live client & server validation (`POST /api/patients`).
- **Patient Directory & Pagination:** Server-side paginated directory (`page`, `limit`, `total`, `total_pages`) with responsive desktop table and mobile/tablet card grid (`GET /api/patients`).
- **Advanced Search & Multi-Filter:** Debounced search across patient name, doctor, department, ward, and exact patient ID, combined with Ward, Department, Doctor, Status, and Admission Date Range (`start_date`, `end_date`) filters.
- **Dashboard Analytics:** Hospital-wide totals, 14-day admissions trend, department distribution, and active ward patient counts (`GET /api/analytics`) visualized with Recharts.
- **Patient Activity History:** Permanent audit trail recording `CREATED`, `UPDATED` (field-level diffs), `DISCHARGED`, and `DELETED` events (retained even after patient deletion) via per-patient history modal and global Activity Log (`GET /api/patients/{id}/activities`, `GET /api/activities`).
- **Sorting:** Sort by recently added, admission date (newest/oldest), name (`A–Z`), or age (`?sort=`).
- **Edit, Discharge & Delete:** Pre-filled edit modal (`PUT`), one-click discharge (`PATCH`), and explicit delete confirmation (`DELETE`).
- **Extras:** Live real-time system clock (topbar and sidebar), clickable status stat cards, CSV export of the active page, and keyboard shortcuts (`/` to focus search, `Esc` to close modals).

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Database connectivity health check |
| `GET` | `/api/options` | Allowed dropdown lists (genders, wards, departments, doctors, statuses) |
| `GET` | `/api/analytics` | Hospital-wide totals, 14-day daily admissions, department & ward counts |
| `GET` | `/api/patients` | Paginated patients with `page`, `limit`, `search`, `ward`, `department`, `doctor`, `status`, `start_date`, `end_date`, `sort` |
| `POST` | `/api/patients` | Validate & admit a new patient (logs `CREATED` activity) |
| `PUT` | `/api/patients/{id}` | Validate & update patient details (logs `UPDATED` field diff) |
| `PATCH` | `/api/patients/{id}/discharge` | Mark an admitted patient as `Discharged` (logs `DISCHARGED` activity) |
| `DELETE` | `/api/patients/{id}` | Permanently delete a patient record (logs `DELETED` activity and retains audit entry) |
| `GET` | `/api/patients/{id}/activities` | Newest-first activity history for a patient |
| `GET` | `/api/activities` | Global recent hospital activity feed |

---

## Project Structure

```text
DScribe/
├── backend/
│   ├── activity_model.py   # PatientActivity audit trail ORM model
│   ├── activity_service.py # Diff builder & activity logger
│   ├── constants.py        # Allowed dropdown values (genders, wards, departments, doctors, statuses)
│   ├── database.py         # SQLAlchemy engine, dotenv loading, Neon-safe pooling
│   ├── main.py             # FastAPI app, CORS, REST endpoints
│   ├── models.py           # Patient SQLAlchemy model & indexes
│   ├── schemas.py          # Pydantic v2 validation & response schemas
│   ├── seed.py             # Idempotent sample patient seeder
│   ├── requirements.txt    # Python dependencies
│   ├── .env.example        # Sample backend environment variables
│   └── tests/              # Pytest API & validation test suite
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ActivityTimeline.jsx
│   │   │   ├── Analytics.jsx
│   │   │   ├── DepartmentChart.jsx
│   │   │   ├── PatientModal.jsx
│   │   │   └── WardChart.jsx
│   │   ├── api.js          # Fetch wrapper & 422 error formatter
│   │   ├── App.jsx         # Dashboard, filters, sorting, CSV export, modals
│   │   ├── main.jsx
│   │   └── styles.css      # Responsive desktop, tablet & mobile styles
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── .env.example        # Sample frontend environment variables
└── render.yaml             # Render Web Service + Static Site blueprint
```

---

## Run Locally

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
uvicorn main:app --reload --port 8000
```
- Optional sample data (60 patients spanning 3 months + activity log entries): `python seed.py`
- Swagger API docs: http://localhost:8000/docs

### 2. Frontend
In a second terminal:
```bash
cd frontend
npm install
cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
npm run dev
```
Open http://localhost:5173.

---

## Tests

The backend test suite uses an isolated temporary SQLite database and does not touch local or production data:

```bash
cd backend
pytest -q
```

---

## Production Deployment (Render + Neon)

1. Create a **Neon PostgreSQL** project and copy its **pooled** connection string.
2. Deploy `backend/` as a **Render Web Service** (`pip install -r requirements.txt`, start command `uvicorn main:app --host 0.0.0.0 --port $PORT`, health check `/api/health`).
3. Set `DATABASE_URL`, `ALLOWED_ORIGINS`, and `PYTHON_VERSION=3.11.9` in Render environment variables.
4. Deploy `frontend/` as a **Render Static Site** (`npm install && npm run build`, publish directory `dist`, rewrite `/*` → `/index.html`).
5. Set `VITE_API_BASE_URL` to the deployed Render backend URL.

---

## Screenshots

### Desktop View
![Careflow Desktop Dashboard](screenshots/desktop.png)

### Mobile View
<img src="screenshots/mobile.png" alt="Careflow Mobile Dashboard" width="380" />

---

*Never commit `.env` files or database credentials. Demo doctor names are fictional placeholders.*
