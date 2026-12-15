from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

def test_options_are_available(client):
    response = client.get("/api/options")
    assert response.status_code == 200
    assert response.json()["doctors"] and response.json()["wards"]

def test_health_checks_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"

def test_create_list_update_and_delete_patient(client, valid_patient):
    created = client.post("/api/patients", json=valid_patient)
    assert created.status_code == 201
    patient_id = created.json()["id"]
    assert created.json()["status"] == "Admitted"
    update_data = {**valid_patient, "ward": "ICU", "doctor": "Dr. Priya Sharma"}
    updated = client.put(f"/api/patients/{patient_id}", json=update_data)
    assert updated.status_code == 200
    assert updated.json()["ward"] == "ICU"
    assert any(row["id"] == patient_id for row in client.get("/api/patients").json())
    assert client.delete(f"/api/patients/{patient_id}").status_code == 204
    assert client.delete(f"/api/patients/{patient_id}").status_code == 404

def test_invalid_name_rejected(client, valid_patient):
    for name in ("Ravi123", "@John", ""):
        assert client.post("/api/patients", json={**valid_patient, "name": name}).status_code == 422

def test_invalid_age_rejected(client, valid_patient):
    for age in (-1, 121, 23.5):
        assert client.post("/api/patients", json={**valid_patient, "age": age}).status_code == 422

def test_age_boundaries_are_accepted(client, valid_patient):
    for age in (0, 120):
        assert client.post("/api/patients", json={**valid_patient, "age": age}).status_code == 201

def test_invalid_ward_rejected(client, valid_patient):
    assert client.post("/api/patients", json={**valid_patient, "ward": "Basement"}).status_code == 422

def test_future_admission_date_rejected(client, valid_patient):
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    future = (today_ist + timedelta(days=1)).isoformat()
    response = client.post("/api/patients", json={**valid_patient, "admission_date": future})
    assert response.status_code == 422
    assert "future" in str(response.json()["detail"]).lower()

def test_search_and_combined_filters(client, valid_patient):
    client.post("/api/patients", json=valid_patient)
    second = {**valid_patient, "name": "Priya Nair", "ward": "ICU", "department": "Cardiology", "doctor": "Dr. Priya Sharma"}
    client.post("/api/patients", json=second)
    response = client.get("/api/patients", params={"search": "pri", "ward": "ICU", "department": "Cardiology", "doctor": "Dr. Priya Sharma"})
    assert response.status_code == 200
    assert [row["name"] for row in response.json()] == ["Priya Nair"]

def test_discharge_and_repeat_discharge(client, valid_patient):
    patient_id = client.post("/api/patients", json=valid_patient).json()["id"]
    assert client.patch(f"/api/patients/{patient_id}/discharge").json()["status"] == "Discharged"
    assert client.patch(f"/api/patients/{patient_id}/discharge").status_code == 409

def test_missing_patient_returns_404(client, valid_patient):
    assert client.put("/api/patients/99999", json=valid_patient).status_code == 404
    assert client.delete("/api/patients/99999").status_code == 404

def test_sort_patients(client, valid_patient):
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    scope = {"ward": "Private Ward", "department": "Neurology", "doctor": "Dr. Kiran Rao"}
    client.post("/api/patients", json={**valid_patient, **scope, "name": "Zara Khan", "age": 50, "admission_date": (today_ist - timedelta(days=2)).isoformat()})
    client.post("/api/patients", json={**valid_patient, **scope, "name": "Aarav Mehta", "age": 20, "admission_date": today_ist.isoformat()})
    by_name = client.get("/api/patients", params={**scope, "sort": "name_asc"}).json()
    assert [row["name"] for row in by_name] == ["Aarav Mehta", "Zara Khan"]
    by_age_desc = client.get("/api/patients", params={**scope, "sort": "age_desc"}).json()
    assert [row["age"] for row in by_age_desc] == [50, 20]
    by_adm_asc = client.get("/api/patients", params={**scope, "sort": "admission_asc"}).json()
    assert [row["name"] for row in by_adm_asc] == ["Zara Khan", "Aarav Mehta"]
    assert client.get("/api/patients", params={**scope, "sort": "unknown"}).status_code == 422
