import re
from datetime import date, datetime
from zoneinfo import ZoneInfo
from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from constants import GENDERS, WARDS, DEPARTMENTS, DOCTORS, STATUSES

class PatientFields(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    age: int = Field(ge=0, le=120)
    gender: str
    ward: str
    department: str
    doctor: str
    admission_date: date

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[A-Za-z]+(?:\s+[A-Za-z]+)*", value):
            raise ValueError("Name must contain letters and spaces only.")
        return value

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, value: str) -> str:
        if value not in GENDERS:
            raise ValueError(f"Gender must be one of: {', '.join(GENDERS)}.")
        return value

    @field_validator("ward")
    @classmethod
    def validate_ward(cls, value: str) -> str:
        if value not in WARDS:
            raise ValueError(f"Ward must be one of: {', '.join(WARDS)}.")
        return value

    @field_validator("department")
    @classmethod
    def validate_department(cls, value: str) -> str:
        if value not in DEPARTMENTS:
            raise ValueError(f"Department must be one of: {', '.join(DEPARTMENTS)}.")
        return value

    @field_validator("doctor")
    @classmethod
    def validate_doctor(cls, value: str) -> str:
        if value not in DOCTORS:
            raise ValueError(f"Doctor must be one of: {', '.join(DOCTORS)}.")
        return value

    @field_validator("admission_date")
    @classmethod
    def validate_admission_date(cls, value: date) -> date:
        today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
        if value > today_ist:
            raise ValueError("Admission date cannot be in the future.")
        return value

class PatientCreate(PatientFields):
    pass

class PatientUpdate(PatientFields):
    pass

class PatientRead(PatientFields):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: Literal["Admitted", "Discharged"]
    created_at: datetime
    updated_at: datetime


class PatientPage(BaseModel):
    items: list[PatientRead]
    total: int
    page: int
    limit: int
    total_pages: int


class ActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_id: Optional[int]
    patient_name: str
    action: str
    description: str
    actor: str
    changes: Optional[dict[str, Any]] = None
    created_at: datetime


class DepartmentCount(BaseModel):
    department: str
    count: int


class WardCount(BaseModel):
    ward: str
    count: int


class DailyAdmission(BaseModel):
    date: str
    count: int


class AnalyticsResponse(BaseModel):
    total_patients: int
    admitted: int
    discharged: int
    by_department: list[DepartmentCount]
    by_ward: list[WardCount]
    daily_admissions: list[DailyAdmission]
