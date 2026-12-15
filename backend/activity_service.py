from datetime import date
from activity_model import PatientActivity

FIELD_LABELS = {
    "name": "Name",
    "age": "Age",
    "gender": "Gender",
    "ward": "Ward",
    "department": "Department",
    "doctor": "Doctor",
    "admission_date": "Admission date",
}


def _serialize_value(value):
    if isinstance(value, date):
        return value.isoformat()
    return value


def compute_patient_changes(patient, updates: dict) -> tuple[dict | None, str]:
    """Compare existing patient fields against updates and build a diff + summary."""
    changes = {}
    parts = []
    for key, new_val in updates.items():
        old_val = getattr(patient, key)
        if old_val != new_val:
            old_serialized = _serialize_value(old_val)
            new_serialized = _serialize_value(new_val)
            changes[key] = {"from": old_serialized, "to": new_serialized}
            label = FIELD_LABELS.get(key, key.replace("_", " ").title())
            parts.append(f"{label} changed from {old_serialized} to {new_serialized}")

    if not parts:
        return None, "Patient details saved with no field changes."
    summary = "; ".join(parts) + "."
    if len(summary) > 500:
        summary = summary[:497] + "..."
    return changes, summary


def log_activity(db, patient, action: str, description: str, changes=None, actor: str = "System"):
    activity = PatientActivity(
        patient_id=patient.id,
        patient_name=patient.name,
        action=action,
        description=description,
        changes=changes,
        actor=actor,
    )
    db.add(activity)
    return activity
