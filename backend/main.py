from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo
from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import Patient
from activity_model import PatientActivity
from activity_service import compute_patient_changes, log_activity
from schemas import (
    ActivityRead,
    AnalyticsResponse,
    PatientCreate,
    PatientPage,
    PatientRead,
    PatientUpdate,
)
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


@app.get("/api/patients", response_model=PatientPage)
def list_patients(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    ward: Optional[str] = Query(default=None),
    department: Optional[str] = Query(default=None),
    doctor: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    sort: str = Query(default="recent"),
    db: Session = Depends(get_db),
):
    order_by = SORT_ORDERS.get(sort)
    if not order_by:
        raise HTTPException(status_code=422, detail="Invalid sort option.")
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="Start date cannot be after end date.")

    query = db.query(Patient)
    if search and search.strip():
        raw_term = search.strip()
        like_term = f"%{raw_term}%"
        predicates = [
            Patient.name.ilike(like_term),
            Patient.doctor.ilike(like_term),
            Patient.department.ilike(like_term),
            Patient.ward.ilike(like_term),
        ]
        id_candidate = raw_term.lstrip("#")
        if id_candidate.isdigit():
            predicates.append(Patient.id == int(id_candidate))
        query = query.filter(or_(*predicates))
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
    if start_date:
        query = query.filter(Patient.admission_date >= start_date)
    if end_date:
        query = query.filter(Patient.admission_date <= end_date)

    total = query.count()
    items = (
        query.order_by(*order_by)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit,
    }


@app.post("/api/patients", response_model=PatientRead, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, db: Session = Depends(get_db)):
    patient = Patient(**payload.model_dump(), status="Admitted")
    db.add(patient)
    db.flush()
    log_activity(db, patient, "CREATED", f"Patient admitted to {patient.ward} ({patient.department}).")
    db.commit()
    db.refresh(patient)
    return patient


@app.put("/api/patients/{patient_id}", response_model=PatientRead)
def update_patient(patient_id: int, payload: PatientUpdate, db: Session = Depends(get_db)):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    updates = payload.model_dump()
    changes, description = compute_patient_changes(patient, updates)
    for key, value in updates.items():
        setattr(patient, key, value)
    patient.updated_at = datetime.now(timezone.utc)
    log_activity(db, patient, "UPDATED", description, changes=changes)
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
    log_activity(
        db,
        patient,
        "DISCHARGED",
        "Status changed from Admitted to Discharged.",
        changes={"status": {"from": "Admitted", "to": "Discharged"}},
    )
    db.commit()
    db.refresh(patient)
    return patient


@app.delete("/api/patients/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.get(Patient, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    log_activity(db, patient, "DELETED", f"Patient record deleted from {patient.ward}.")
    db.flush()
    # Clear patient_id consistently across both PostgreSQL and SQLite before deleting the row.
    db.query(PatientActivity).filter(PatientActivity.patient_id == patient_id).update(
        {"patient_id": None},
        synchronize_session=False,
    )
    db.delete(patient)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/api/patients/{patient_id}/activities", response_model=list[ActivityRead])
def list_patient_activities(patient_id: int, db: Session = Depends(get_db)):
    activities = (
        db.query(PatientActivity)
        .filter(PatientActivity.patient_id == patient_id)
        .order_by(PatientActivity.created_at.desc(), PatientActivity.id.desc())
        .all()
    )
    if not activities and db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found.")
    return activities


@app.get("/api/activities", response_model=list[ActivityRead])
def list_recent_activities(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    return (
        db.query(PatientActivity)
        .order_by(PatientActivity.created_at.desc(), PatientActivity.id.desc())
        .limit(limit)
        .all()
    )


@app.get("/api/analytics", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)):
    total_patients = db.query(func.count(Patient.id)).scalar() or 0
    admitted = db.query(func.count(Patient.id)).filter(Patient.status == "Admitted").scalar() or 0
    discharged = db.query(func.count(Patient.id)).filter(Patient.status == "Discharged").scalar() or 0

    department_rows = (
        db.query(Patient.department, func.count(Patient.id))
        .filter(Patient.status == "Admitted")
        .group_by(Patient.department)
        .order_by(func.count(Patient.id).desc(), Patient.department.asc())
        .all()
    )
    ward_rows = (
        db.query(Patient.ward, func.count(Patient.id))
        .filter(Patient.status == "Admitted")
        .group_by(Patient.ward)
        .order_by(func.count(Patient.id).desc(), Patient.ward.asc())
        .all()
    )

    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    start_window = today_ist - timedelta(days=13)
    daily_rows = (
        db.query(Patient.admission_date, func.count(Patient.id))
        .filter(Patient.admission_date >= start_window, Patient.admission_date <= today_ist)
        .group_by(Patient.admission_date)
        .order_by(Patient.admission_date.asc())
        .all()
    )
    daily_map = {row_date: count for row_date, count in daily_rows}
    daily_admissions = [
        {
            "date": (start_window + timedelta(days=offset)).isoformat(),
            "count": daily_map.get(start_window + timedelta(days=offset), 0),
        }
        for offset in range(14)
    ]

    return {
        "total_patients": total_patients,
        "admitted": admitted,
        "discharged": discharged,
        "by_department": [{"department": dept, "count": count} for dept, count in department_rows],
        "by_ward": [{"ward": ward, "count": count} for ward, count in ward_rows],
        "daily_admissions": daily_admissions,
    }
