from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=160)
    tenant_name: str = Field(min_length=2, max_length=160)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    display_name: str


class TenantResponse(BaseModel):
    id: UUID
    name: str
    timezone: str
    role: str


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class DepartmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    is_active: bool


class EquipmentCreate(BaseModel):
    tag: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=80)
    department_id: UUID | None = None


class EquipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    tag: str
    name: str
    category: str
    status: str
    department_id: UUID | None


class ProductionCreate(BaseModel):
    metric_key: str = Field(min_length=1, max_length=100)
    value: Decimal
    unit: str = Field(min_length=1, max_length=40)
    shift_label: str = Field(min_length=1, max_length=100)
    event_at: datetime
    department_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("event_at")
    @classmethod
    def event_must_have_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("event_at must include a timezone offset")
        return value


class ProductionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    metric_key: str
    value: Decimal
    unit: str
    shift_label: str | None
    source: str
    event_at: datetime
    received_at: datetime
    approval_status: str
    department_id: UUID | None
    notes: str | None


class BreakdownCreate(BaseModel):
    equipment_id: UUID
    category: str = Field(min_length=1, max_length=80)
    started_at: datetime | None = None
    notes: str = Field(default="", max_length=4000)

    @field_validator("started_at")
    @classmethod
    def start_must_have_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("started_at must include a timezone offset")
        return value


class BreakdownUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(open|assigned|in_progress|resolved)$")
    assigned_to: UUID | None = None
    ended_at: datetime | None = None
    resolution_notes: str | None = Field(default=None, max_length=4000)

    @field_validator("ended_at")
    @classmethod
    def end_must_have_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("ended_at must include a timezone offset")
        return value


class BreakdownResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    equipment_id: UUID
    reported_by: UUID
    assigned_to: UUID | None
    reported_at: datetime
    started_at: datetime | None
    ended_at: datetime | None
    category: str
    notes: str
    resolution_notes: str | None
    status: str


class ShiftReportCreate(BaseModel):
    shift_name: str = Field(min_length=1, max_length=100)
    shift_started_at: datetime
    shift_ended_at: datetime
    summary: str = Field(min_length=1, max_length=8000)
    pending_actions: str = Field(default="", max_length=8000)


class ShiftReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    author_id: UUID
    shift_name: str
    shift_started_at: datetime
    shift_ended_at: datetime
    summary: str
    pending_actions: str
    submitted_at: datetime
    acknowledged_at: datetime | None
