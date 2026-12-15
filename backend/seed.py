from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from constants import DEPARTMENTS, DOCTORS, GENDERS, WARDS
from database import Base, SessionLocal, engine
from models import Patient
from activity_model import PatientActivity
from schemas import PatientCreate

IST = ZoneInfo("Asia/Kolkata")

# First 10 preserve the original sample records; 50 additional records span the past 3 months (90 days).
FIRST_TEN = [
    ("Aarav Sharma", 42, "Male", "ICU", "Cardiology", "Dr. Rajesh Kumar", 2, "Admitted"),
    ("Neha Verma", 29, "Female", "Maternity Ward", "OBG", "Dr. Priya Sharma", 1, "Admitted"),
    ("Rohan Deshmukh", 64, "Male", "Private Ward", "Neurology", "Dr. Arjun Reddy", 5, "Admitted"),
    ("Anika Nair", 8, "Female", "Pediatric Ward", "Pediatrics", "Dr. Sneha Rao", 3, "Admitted"),
    ("Karan Malhotra", 35, "Male", "Emergency", "Emergency", "Dr. Vikram Singh", 0, "Admitted"),
    ("Meenakshi Iyer", 54, "Female", "Semi-Private Ward", "Orthopedics", "Dr. Ananya Patel", 4, "Admitted"),
    ("Siddharth Joshi", 48, "Male", "General Ward", "Surgery", "Dr. Meera Nair", 7, "Discharged"),
    ("Divya Kulkarni", 38, "Female", "General Ward", "General Medicine", "Dr. Kiran Rao", 9, "Discharged"),
    ("Samir Kapoor", 31, "Other", "Semi-Private Ward", "General Medicine", "Dr. Rajesh Kumar", 1, "Admitted"),
    ("Lakshmi Menon", 71, "Female", "ICU", "Cardiology", "Dr. Priya Sharma", 11, "Discharged"),
]

EXTRA_NAMES = [
    ("Aditya Rao", 52, "Male"),
    ("Priya Nair", 27, "Female"),
    ("Vikramaditya Sen", 61, "Male"),
    ("Kavya Krishnan", 34, "Female"),
    ("Nikhil Gupta", 45, "Male"),
    ("Shreya Chatterjee", 24, "Female"),
    ("Arjun Bansal", 11, "Male"),
    ("Pooja Hegde", 39, "Female"),
    ("Manish Tiwari", 58, "Male"),
    ("Snehal Patil", 31, "Female"),
    ("Devendra Chauhan", 67, "Male"),
    ("Ishita Roy", 22, "Female"),
    ("Pranav Kulkarni", 44, "Male"),
    ("Ritika Saxena", 36, "Female"),
    ("Harish Gowda", 73, "Male"),
    ("Tanvi Deshpande", 19, "Female"),
    ("Gaurav Mishra", 49, "Male"),
    ("Bhavna Choudhary", 41, "Female"),
    ("Yashwant Bhosale", 62, "Male"),
    ("Nandini Subramanian", 55, "Female"),
    ("Kunal Shetty", 28, "Male"),
    ("Aishwarya Menon", 33, "Female"),
    ("Sandeep Agarwal", 47, "Male"),
    ("Swati Joshi", 26, "Female"),
    ("Tarun Khanna", 59, "Male"),
    ("Pallavi Gokhale", 43, "Female"),
    ("Deepak Verma", 37, "Male"),
    ("Madhuri Dixit", 66, "Female"),
    ("Omkar Shinde", 14, "Male"),
    ("Keerthi Suresh", 30, "Female"),
    ("Vivek Oberoi", 51, "Male"),
    ("Sonalika Das", 40, "Female"),
    ("Rajiv Nambiar", 69, "Male"),
    ("Anjali Bhat", 25, "Female"),
    ("Mohit Raina", 32, "Male"),
    ("Geeta Phogat", 46, "Female"),
    ("Ashwin Ravichandran", 57, "Male"),
    ("Rashi Agarwal", 29, "Female"),
    ("Chetan Bhagat", 63, "Male"),
    ("Usha Uthup", 76, "Female"),
    ("Farhan Akhtar", 41, "Male"),
    ("Zoya Siddiqui", 23, "Other"),
    ("Nitin Gadkari", 68, "Male"),
    ("Simran Kaur", 35, "Female"),
    ("Tushar Deshmukh", 17, "Male"),
    ("Rekha Pillai", 60, "Female"),
    ("Surya Prakash", 44, "Male"),
    ("Lata Mangeshkar", 82, "Female"),
    ("Ritesh Sinha", 38, "Male"),
    ("Shalini Pandey", 27, "Female"),
]

# Spread offsets across the past 90 days (3 months), denser in the last 14 days for trend visibility.
DAY_OFFSETS = [
    0, 0, 1, 1, 2, 2, 3, 4, 4, 5,
    6, 7, 8, 9, 10, 11, 12, 13, 14, 16,
    18, 20, 22, 24, 26, 28, 30, 32, 35, 38,
    41, 44, 47, 50, 53, 56, 59, 62, 65, 68,
    71, 74, 77, 80, 82, 84, 86, 87, 88, 90,
]

DELETED_HISTORY_SAMPLES = [
    ("Ramesh Krishnan", "General Ward", "Duplicate registration removed after intake review.", 6),
    ("Alka Mukherjee", "Emergency", "Transferred to external trauma center before admission.", 19),
    ("Dinesh Solanki", "Semi-Private Ward", "Cancelled pre-admission booking.", 42),
]


def _ist_timestamp(admit_date, hour=10, minute=15):
    return datetime.combine(admit_date, time(hour, minute), tzinfo=IST).astimezone(timezone.utc)


def build_sample_patients():
    today = datetime.now(IST).date()
    records = []

    for name, age, gender, ward, department, doctor, days_ago, status in FIRST_TEN:
        records.append(
            {
                "name": name,
                "age": age,
                "gender": gender,
                "ward": ward,
                "department": department,
                "doctor": doctor,
                "admission_date": today - timedelta(days=days_ago),
                "status": status,
                "had_transfer": name == "Aarav Sharma",
            }
        )

    for idx, (name, age, gender) in enumerate(EXTRA_NAMES):
        days_ago = DAY_OFFSETS[idx % len(DAY_OFFSETS)]
        admit_date = today - timedelta(days=days_ago)

        if age <= 14:
            ward = "Pediatric Ward"
            department = "Pediatrics"
        elif gender == "Female" and 21 <= age <= 34 and idx % 4 == 1:
            ward = "Maternity Ward"
            department = "OBG"
        else:
            ward = WARDS[idx % len(WARDS)]
            department = DEPARTMENTS[(idx * 3 + 1) % len(DEPARTMENTS)]

        doctor = DOCTORS[idx % len(DOCTORS)]
        status = "Discharged" if (days_ago >= 15 and idx % 3 != 0) or (days_ago >= 6 and idx % 4 == 0) else "Admitted"

        records.append(
            {
                "name": name,
                "age": age,
                "gender": gender,
                "ward": ward,
                "department": department,
                "doctor": doctor,
                "admission_date": admit_date,
                "status": status,
                "had_transfer": idx % 5 == 0,
            }
        )

    return records


def _add_activity(db, patient, action, description, created_at, changes=None, actor="System"):
    db.add(
        PatientActivity(
            patient_id=patient.id if hasattr(patient, "id") else None,
            patient_name=patient.name if hasattr(patient, "name") else patient,
            action=action,
            description=description,
            changes=changes,
            actor=actor,
            created_at=created_at,
        )
    )


def seed_patients() -> tuple[int, int]:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    inserted_patients = 0
    inserted_activities = 0
    today = datetime.now(IST).date()

    try:
        # 1. Insert new sample patients (idempotent by name) + their lifecycle activities.
        for idx, item in enumerate(build_sample_patients()):
            payload = PatientCreate(
                name=item["name"],
                age=item["age"],
                gender=item["gender"],
                ward=item["ward"],
                department=item["department"],
                doctor=item["doctor"],
                admission_date=item["admission_date"],
            )
            exists = db.query(Patient).filter(Patient.name == payload.name).first()
            if exists:
                continue

            admit_ts = _ist_timestamp(payload.admission_date, hour=8 + (idx % 10), minute=(idx * 7) % 60)
            patient = Patient(
                **payload.model_dump(),
                status=item["status"],
                created_at=admit_ts,
                updated_at=admit_ts,
            )
            db.add(patient)
            db.flush()
            inserted_patients += 1

            _add_activity(
                db,
                patient,
                "CREATED",
                f"Patient admitted to {patient.ward} ({patient.department}).",
                admit_ts,
            )
            inserted_activities += 1

            if item.get("had_transfer"):
                prev_ward = "General Ward" if patient.ward != "General Ward" else "Emergency"
                prev_doc = DOCTORS[(idx + 2) % len(DOCTORS)]
                edit_ts = min(admit_ts + timedelta(hours=6), datetime.now(timezone.utc))
                changes = {"ward": {"from": prev_ward, "to": patient.ward}}
                desc = f"Ward changed from {prev_ward} to {patient.ward}"
                if prev_doc != patient.doctor:
                    changes["doctor"] = {"from": prev_doc, "to": patient.doctor}
                    desc += f"; Doctor changed from {prev_doc} to {patient.doctor}"
                _add_activity(db, patient, "UPDATED", desc + ".", edit_ts, changes=changes)
                patient.updated_at = edit_ts
                inserted_activities += 1

            if item["status"] == "Discharged":
                discharge_ts = min(admit_ts + timedelta(days=2, hours=4), datetime.now(timezone.utc))
                _add_activity(
                    db,
                    patient,
                    "DISCHARGED",
                    "Status changed from Admitted to Discharged.",
                    discharge_ts,
                    changes={"status": {"from": "Admitted", "to": "Discharged"}},
                )
                patient.updated_at = discharge_ts
                inserted_activities += 1

        # 2. Backfill activities for any pre-existing records that don't have history yet.
        active_patient_ids = {
            row[0] for row in db.query(PatientActivity.patient_id).filter(PatientActivity.patient_id.is_not(None)).all()
        }
        for patient in db.query(Patient).all():
            if patient.id in active_patient_ids:
                continue
            admit_ts = _ist_timestamp(patient.admission_date, hour=9, minute=30)
            _add_activity(
                db,
                patient,
                "CREATED",
                f"Patient admitted to {patient.ward} ({patient.department}).",
                admit_ts,
            )
            inserted_activities += 1
            if patient.status == "Discharged":
                discharge_ts = min(admit_ts + timedelta(days=2), datetime.now(timezone.utc))
                _add_activity(
                    db,
                    patient,
                    "DISCHARGED",
                    "Status changed from Admitted to Discharged.",
                    discharge_ts,
                    changes={"status": {"from": "Admitted", "to": "Discharged"}},
                )
                inserted_activities += 1

        # 3. Add historical deleted-record audit entries (idempotent).
        for name, ward, note, days_ago in DELETED_HISTORY_SAMPLES:
            exists = (
                db.query(PatientActivity)
                .filter(PatientActivity.action == "DELETED", PatientActivity.patient_name == name)
                .first()
            )
            if exists:
                continue
            deleted_ts = _ist_timestamp(today - timedelta(days=days_ago), hour=15, minute=40)
            _add_activity(
                db,
                name,
                "DELETED",
                f"Patient record deleted from {ward}. {note}",
                deleted_ts,
            )
            inserted_activities += 1

        db.commit()
    finally:
        db.close()

    return inserted_patients, inserted_activities


if __name__ == "__main__":
    patients_added, activities_added = seed_patients()
    print(f"Seeded {patients_added} patient(s) and {activities_added} activity log event(s).")
