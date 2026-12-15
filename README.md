# Patient Admission Management App

A responsive patient admission dashboard built for the DScribe Full Stack Developer Intern Round 1 task.

## Tech stack
- Frontend: React 18 + Vite
- Backend: Python + FastAPI + SQLAlchemy
- Database: PostgreSQL (Neon in production); SQLite for local-only development
- Hosting target: Render Static Site + Render Web Service

## Project structure
```text
backend/    FastAPI application, SQLAlchemy model, Pydantic validation and tests
frontend/   React application and responsive UI
plan.md     Project plan and requirements
```

## Run locally
### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
uvicorn main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

### 2. Frontend
In a second terminal:
```bash
cd frontend
npm install
cp .env.example .env  # Windows PowerShell: Copy-Item .env.example .env
npm run dev
```
Open http://localhost:5173.

## Tests
The backend test suite uses an isolated temporary SQLite database and does not touch local or production patient data.

```bash
cd backend
pytest -q
```

## Production deployment
1. Create a Neon PostgreSQL database and copy its pooled connection string.
2. Deploy `backend/` as a Render Web Service. Build command: `pip install -r requirements.txt`; start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`.
3. Set `DATABASE_URL` to the Neon connection string and `ALLOWED_ORIGINS` to the deployed frontend origin (comma-separated origins are supported).
4. Deploy `frontend/` as a Render Static Site. Build command: `npm install && npm run build`; publish directory: `dist`.
5. Set `VITE_API_BASE_URL` to the backend URL. Add an SPA rewrite from `/*` to `/index.html`.
6. Verify `/api/health`, create a test patient, restart the backend, and confirm the record remains available.

Never commit `.env` files or database credentials. The demo doctor names are fictional placeholders.
