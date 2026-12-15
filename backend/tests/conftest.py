import os
import tempfile
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Configure an isolated test database before importing the application.
_TEMP_DIR = tempfile.TemporaryDirectory(prefix="patient-admission-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TEMP_DIR.name) / 'test.db'}"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:5173"

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import app  # noqa: E402

@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client

@pytest.fixture()
def valid_patient():
    return {
        "name": "Aarav Sharma", "age": 32, "gender": "Male",
        "ward": "General Ward", "department": "General Medicine",
        "doctor": "Dr. Rajesh Kumar", "admission_date": datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat(),
    }
