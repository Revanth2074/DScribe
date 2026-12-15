from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from typing import Optional
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import Patient
from schemas import PatientCreate, PatientRead, PatientUpdate
from constants import OPTIONS

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="Patient Admission Management API", version="1.0.0", lifespan=lifespan)
origins = [x.strip() for x in __import__("os").getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable.") from exc

@app.get("/api/options")
def get_options():
    return OPTIONS

SORT_ORDERS = {
    "recent": (Patient.created_at.desc(), Patient.id.desc()),
    "admission_desc": (Patient.admission_date.desc(), Patient.id.desc()),
    "admission_asc": (Patient.admission_date.asc(), Patient.id.asc()),
    "name_asc": (Patient.name.asc(), Patient.id.asc()),
    "age_asc": (Patient.age.asc(), Patient.id.asc()),
    "age_desc": (Patient.age.desc(), Patient.id.desc()),
}

@app.get("/api/patients", response_model=list[PatientRead])
def list_patients(
    search: Optional[str] = Query(default=None),
    ward: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    doctor: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    sort: str = Query(default="recent"),
    db: Session = Depends(get_db),
):
    order_by = SORT_ORDERS.get(sort)
    if not order_by:
        raise HTTPException(status_code=422, detail="Invalid sort option.")
    query = db.query(Patient)
    if search and search.strip():
        query = query.filter(Patient.name.ilike(f"%{search.strip()}%"))
    if ward:
        query = query.filter(Patient.ward == ward)
    if department:
        query = query.filter(Patient.department == department)
    if doctor:
        query = query.filter(Patient.doctor == doctor)
    if status_filter:
        if status_filter not in OPTIONS["statuses"]:
            raise HTTPException(status_code=422, detail="Status must be Admitted or Discharged.")
        query = query.filter(Patient.status == status_filter)
    return query.order_by(*order_by).all()

@app.post("/api/patients", response_model=PatientRead, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, db: Session = Depends(get_db)):
    patient = Patient(**payload.model_dump(), status="Admitted")
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient

@app.put("/api/patients/{patient_id}", response_model=PatientRead)
def update_patient(patient_id: int, payload: PatientUpdate, db: Session = Depends(get_db)):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    for key, value in payload.model_dump().items():
        setattr(patient, key, value)
    patient.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(patient)
    return patient

@app.patch("/api/patients/{patient_id}/discharge", response_model=PatientRead)
def discharge_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    if patient.status == "Discharged":
        raise HTTPException(status_code=409, detail="Patient is already discharged.")
    patient.status = "Discharged"
    patient.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(patient)
    return patient

@app.delete("/api/patients/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    db.delete(patient)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
