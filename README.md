# Careflow · Patient Admission Management App

A responsive patient admission management console built for the **DScribe (Unriddle Technologies Pvt Ltd) – Full Stack Developer Intern Round 1 Task**.

## Live Links

- **Live Web App (Frontend):** https://dscribe-patient-admission-app.onrender.com/
- **GitHub Repository:** https://github.com/Revanth2074/DScribe

---

## Tech Stack

- **Frontend:** React 18, Vite, Lucide Icons, custom responsive CSS (Desktop, Tablet & Mobile)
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
3. **Persistence Layer (`backend/database.py`, `backend/models.py`)**:
   - SQLAlchemy ORM manages the indexed `patients` table (`ix_patients_name`, `ix_patients_ward_department_doctor`) with `pool_pre_ping=True` and `pool_recycle=300` for resilient Neon serverless connections.

---

## Features

- **Admit Patient:** Modal form with live client & server validation (`POST /api/patients`).
- **Patient Directory:** Responsive table on desktop and card grid on mobile/tablet (`GET /api/patients`).
- **Search & Multi-Filter:** Debounced case-insensitive name search (`ILIKE`) combined with Ward, Department, Doctor, and Status filters (`AND` logic).
- **Sorting:** Sort by recently added, admission date (newest/oldest), name (`A–Z`), or age (`?sort=`).
- **Edit Patient:** Pre-filled edit modal with full validation (`PUT /api/patients/{id}`).
- **Discharge Patient:** One-click status update from `Admitted` to `Discharged` (`PATCH /api/patients/{id}/discharge`).
- **Delete with Confirmation:** Explicit confirmation modal displaying patient name and ward (`DELETE /api/patients/{id}`).
- **Extras:** Clickable status stat cards, CSV export of the current filtered view, and keyboard shortcuts (`/` to focus search, `Esc` to close modals).

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Database connectivity health check |
| `GET` | `/api/options` | Allowed dropdown lists (genders, wards, departments, doctors, statuses) |
| `GET` | `/api/patients` | List patients with optional `search`, `ward`, `department`, `doctor`, `status`, `sort` |
| `POST` | `/api/patients` | Validate & admit a new patient |
| `PUT` | `/api/patients/{id}` | Validate & update patient details |
| `PATCH` | `/api/patients/{id}/discharge` | Mark an admitted patient as `Discharged` |
| `DELETE` | `/api/patients/{id}` | Permanently delete a patient record |

---

## Project Structure

```text
DScribe/
├── backend/
│   ├── constants.py        # Allowed dropdown values (genders, wards, departments, doctors, statuses)
│   ├── database.py         # SQLAlchemy engine, dotenv loading, Neon-safe pooling
│   ├── main.py             # FastAPI app, CORS, REST endpoints
│   ├── models.py           # Patient SQLAlchemy model & indexes
│   ├── schemas.py          # Pydantic v2 validation schemas
│   ├── seed.py             # Idempotent sample patient seeder
│   ├── requirements.txt    # Python dependencies
│   ├── .env.example        # Sample backend environment variables
│   └── tests/              # Pytest API & validation test suite
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   └── PatientModal.jsx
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
- Optional sample data: `python seed.py`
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

> Add desktop and mobile screenshots of the live app under `screenshots/` (e.g., `screenshots/desktop.png` and `screenshots/mobile.png`) and embed them here before submission.

---

*Never commit `.env` files or database credentials. Demo doctor names are fictional placeholders.*
