from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from database import Base, SessionLocal, engine
from models import Patient
import activity_model  # noqa: F401
from activity_service import log_activity
from schemas import PatientCreate


def build_sample_patients():
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    return [
        {
            "name": "Aarav Sharma",
            "age": 42,
            "gender": "Male",
            "ward": "ICU",
            "department": "Cardiology",
            "doctor": "Dr. Rajesh Kumar",
            "admission_date": today - timedelta(days=2),
            "status": "Admitted",
        },
        {
            "name": "Neha Verma",
            "age": 29,
            "gender": "Female",
            "ward": "Maternity Ward",
            "department": "OBG",
            "doctor": "Dr. Priya Sharma",
            "admission_date": today - timedelta(days=1),
            "status": "Admitted",
        },
        {
            "name": "Rohan Deshmukh",
            "age": 64,
            "gender": "Male",
            "ward": "Private Ward",
            "department": "Neurology",
            "doctor": "Dr. Arjun Reddy",
            "admission_date": today - timedelta(days=5),
            "status": "Admitted",
        },
        {
            "name": "Anika Nair",
            "age": 8,
            "gender": "Female",
            "ward": "Pediatric Ward",
            "department": "Pediatrics",
            "doctor": "Dr. Sneha Rao",
            "admission_date": today - timedelta(days=3),
            "status": "Admitted",
        },
        {
            "name": "Karan Malhotra",
            "age": 35,
            "gender": "Male",
            "ward": "Emergency",
            "department": "Emergency",
            "doctor": "Dr. Vikram Singh",
            "admission_date": today,
            "status": "Admitted",
        },
        {
            "name": "Meenakshi Iyer",
            "age": 54,
            "gender": "Female",
            "ward": "Semi-Private Ward",
            "department": "Orthopedics",
            "doctor": "Dr. Ananya Patel",
            "admission_date": today - timedelta(days=4),
            "status": "Admitted",
        },
        {
            "name": "Siddharth Joshi",
            "age": 48,
            "gender": "Male",
            "ward": "General Ward",
            "department": "Surgery",
            "doctor": "Dr. Meera Nair",
            "admission_date": today - timedelta(days=7),
            "status": "Discharged",
        },
        {
            "name": "Divya Kulkarni",
            "age": 38,
            "gender": "Female",
            "ward": "General Ward",
            "department": "General Medicine",
            "doctor": "Dr. Kiran Rao",
            "admission_date": today - timedelta(days=9),
            "status": "Discharged",
        },
        {
            "name": "Samir Kapoor",
            "age": 31,
            "gender": "Other",
            "ward": "Semi-Private Ward",
            "department": "General Medicine",
            "doctor": "Dr. Rajesh Kumar",
            "admission_date": today - timedelta(days=1),
            "status": "Admitted",
        },
        {
            "name": "Lakshmi Menon",
            "age": 71,
            "gender": "Female",
            "ward": "ICU",
            "department": "Cardiology",
            "doctor": "Dr. Priya Sharma",
            "admission_date": today - timedelta(days=11),
            "status": "Discharged",
        },
    ]


def seed_patients() -> int:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    inserted = 0
    try:
        for item in build_sample_patients():
            status_value = item["status"]
            payload = PatientCreate(
                name=item["name"],
                age=item["age"],
                gender=item["gender"],
                ward=item["ward"],
                department=item["department"],
                doctor=item["doctor"],
                admission_date=item["admission_date"],
            )
            exists = (
                db.query(Patient)
                .filter(
                    Patient.name == payload.name,
                    Patient.admission_date == payload.admission_date,
                )
                .first()
            )
            if exists:
                continue
            patient = Patient(**payload.model_dump(), status=status_value)
            db.add(patient)
            db.flush()
            log_activity(db, patient, "CREATED", f"Patient admitted to {patient.ward} ({patient.department}).")
            if status_value == "Discharged":
                log_activity(
                    db,
                    patient,
                    "DISCHARGED",
                    "Status changed from Admitted to Discharged.",
                    changes={"status": {"from": "Admitted", "to": "Discharged"}},
                )
            inserted += 1
        db.commit()
    finally:
        db.close()
    return inserted


if __name__ == "__main__":
    added = seed_patients()
    print(f"Seeded {added} patient record(s).")
