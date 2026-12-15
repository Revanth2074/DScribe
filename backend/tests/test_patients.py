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

    listing = client.get("/api/patients", params={"limit": 100}).json()
    assert any(row["id"] == patient_id for row in listing["items"])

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
    second = {
        **valid_patient,
        "name": "Priya Nair",
        "ward": "ICU",
        "department": "Cardiology",
        "doctor": "Dr. Priya Sharma",
    }
    created = client.post("/api/patients", json=second).json()

    response = client.get(
        "/api/patients",
        params={"search": "pri", "ward": "ICU", "department": "Cardiology", "doctor": "Dr. Priya Sharma"},
    )
    assert response.status_code == 200
    assert [row["name"] for row in response.json()["items"]] == ["Priya Nair"]

    # Search by doctor and by exact patient ID
    by_doctor = client.get("/api/patients", params={"search": "Dr. Priya Sharma", "limit": 50}).json()
    assert any(row["id"] == created["id"] for row in by_doctor["items"])

    by_id = client.get("/api/patients", params={"search": str(created["id"])}).json()
    assert any(row["id"] == created["id"] for row in by_id["items"])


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
    client.post(
        "/api/patients",
        json={**valid_patient, **scope, "name": "Zara Khan", "age": 50, "admission_date": (today_ist - timedelta(days=2)).isoformat()},
    )
    client.post(
        "/api/patients",
        json={**valid_patient, **scope, "name": "Aarav Mehta", "age": 20, "admission_date": today_ist.isoformat()},
    )

    by_name = client.get("/api/patients", params={**scope, "sort": "name_asc"}).json()["items"]
    assert [row["name"] for row in by_name] == ["Aarav Mehta", "Zara Khan"]

    by_age_desc = client.get("/api/patients", params={**scope, "sort": "age_desc"}).json()["items"]
    assert [row["age"] for row in by_age_desc] == [50, 20]

    by_adm_asc = client.get("/api/patients", params={**scope, "sort": "admission_asc"}).json()["items"]
    assert [row["name"] for row in by_adm_asc] == ["Zara Khan", "Aarav Mehta"]

    assert client.get("/api/patients", params={**scope, "sort": "unknown"}).status_code == 422


def test_pagination_date_range_and_empty_results(client, valid_patient):
    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    scope = {"ward": "Maternity Ward", "department": "OBG", "doctor": "Dr. Sneha Rao"}
    for idx in range(3):
        client.post(
            "/api/patients",
            json={
                **valid_patient,
                **scope,
                "name": f"Patient {chr(65 + idx)}",
                "admission_date": (today_ist - timedelta(days=idx)).isoformat(),
            },
        )

    page1 = client.get("/api/patients", params={**scope, "page": 1, "limit": 2}).json()
    assert page1["total"] == 3
    assert page1["limit"] == 2
    assert page1["total_pages"] == 2
    assert len(page1["items"]) == 2

    page2 = client.get("/api/patients", params={**scope, "page": 2, "limit": 2}).json()
    assert len(page2["items"]) == 1

    filtered_dates = client.get(
        "/api/patients",
        params={**scope, "start_date": today_ist.isoformat(), "end_date": today_ist.isoformat()},
    ).json()
    assert filtered_dates["total"] == 1
    assert filtered_dates["items"][0]["name"] == "Patient A"

    empty = client.get("/api/patients", params={"search": "NoSuchPatientNameXYZ"}).json()
    assert empty["items"] == []
    assert empty["total"] == 0
    assert empty["total_pages"] == 0

    assert client.get("/api/patients", params={"page": 0}).status_code == 422
    assert client.get("/api/patients", params={"limit": 101}).status_code == 422
    assert (
        client.get(
            "/api/patients",
            params={"start_date": today_ist.isoformat(), "end_date": (today_ist - timedelta(days=1)).isoformat()},
        ).status_code
        == 422
    )


def test_patient_activity_lifecycle_and_deletion_preserved(client, valid_patient):
    created = client.post("/api/patients", json={**valid_patient, "name": "Rahul Sharma"}).json()
    patient_id = created["id"]

    client.put(
        f"/api/patients/{patient_id}",
        json={**valid_patient, "name": "Rahul Sharma", "ward": "ICU", "doctor": "Dr. Priya Sharma"},
    )
    client.patch(f"/api/patients/{patient_id}/discharge")

    history = client.get(f"/api/patients/{patient_id}/activities")
    assert history.status_code == 200
    events = history.json()
    assert [e["action"] for e in events] == ["DISCHARGED", "UPDATED", "CREATED"]
    assert events[1]["changes"]["ward"] == {"from": "General Ward", "to": "ICU"}
    assert events[1]["changes"]["doctor"] == {"from": "Dr. Rajesh Kumar", "to": "Dr. Priya Sharma"}
    assert events[0]["changes"]["status"] == {"from": "Admitted", "to": "Discharged"}

    assert client.delete(f"/api/patients/{patient_id}").status_code == 204

    feed = client.get("/api/activities", params={"limit": 10}).json()
    deleted_events = [e for e in feed if e["action"] == "DELETED" and e["patient_name"] == "Rahul Sharma"]
    assert len(deleted_events) == 1
    assert deleted_events[0]["patient_id"] is None


def test_analytics_matches_database_records(client, valid_patient):
    before = client.get("/api/analytics").json()
    p1 = client.post(
        "/api/patients",
        json={**valid_patient, "name": "Analytics One", "ward": "Emergency", "department": "Emergency"},
    ).json()
    p2 = client.post(
        "/api/patients",
        json={**valid_patient, "name": "Analytics Two", "ward": "Emergency", "department": "Emergency"},
    ).json()
    client.patch(f"/api/patients/{p2['id']}/discharge")

    after = client.get("/api/analytics").json()
    assert after["total_patients"] == before["total_patients"] + 2
    assert after["admitted"] == before["admitted"] + 1
    assert after["discharged"] == before["discharged"] + 1
    assert len(after["daily_admissions"]) == 14

    before_emg_dept = next((d["count"] for d in before["by_department"] if d["department"] == "Emergency"), 0)
    after_emg_dept = next((d["count"] for d in after["by_department"] if d["department"] == "Emergency"), 0)
    assert after_emg_dept == before_emg_dept + 1

    before_emg_ward = next((w["count"] for w in before["by_ward"] if w["ward"] == "Emergency"), 0)
    after_emg_ward = next((w["count"] for w in after["by_ward"] if w["ward"] == "Emergency"), 0)
    assert after_emg_ward == before_emg_ward + 1

    # Clean up admitted patient created for analytics assertion
    client.delete(f"/api/patients/{p1['id']}")
