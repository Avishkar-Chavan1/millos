from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)


class TimestampResponse(BaseModel):
    @field_serializer("*")
    def timestamp_with_offset(self, value):
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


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


class EquipmentResponse(TimestampResponse):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    tag: str
    name: str
    category: str
    status: str
    department_id: UUID | None
    archived_at: datetime | None
    archived_by: UUID | None
    archive_reason: str | None


class DispositionReason(BaseModel):
    reason: str = Field(min_length=8, max_length=1000)

    @field_validator("reason")
    @classmethod
    def reason_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 8:
            raise ValueError("reason must contain at least 8 characters")
        return value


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

    @field_validator("value")
    @classmethod
    def value_must_be_finite(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("value must be finite")
        return value

    @field_validator("metric_key", "unit", "shift_label")
    @classmethod
    def production_labels_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value must not be blank")
        return value


class ProductionResponse(TimestampResponse):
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
    voided_at: datetime | None
    voided_by: UUID | None
    void_reason: str | None
    entered_by: UUID | None
    entered_by_name: str | None
    approved_by: UUID | None
    approved_by_name: str | None
    approved_at: datetime | None
    department_id: UUID | None
    notes: str | None


class ProductionCorrection(BaseModel):
    reason: str = Field(min_length=8, max_length=1000)
    metric_key: str | None = Field(default=None, min_length=1, max_length=100)
    value: Decimal | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=40)
    shift_label: str | None = Field(default=None, min_length=1, max_length=100)
    event_at: datetime | None = None
    department_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def requires_correction_field(self) -> "ProductionCorrection":
        if not self.model_fields_set.difference({"reason"}):
            raise ValueError("At least one production field must be corrected")
        for field in ("metric_key", "value", "unit", "shift_label", "event_at"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be cleared")
        return self

    @field_validator("reason", "metric_key", "unit", "shift_label")
    @classmethod
    def correction_text_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("value must not be blank")
        return value

    @field_validator("event_at")
    @classmethod
    def corrected_event_must_have_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("event_at must include a timezone offset")
        return value

    @field_validator("value")
    @classmethod
    def corrected_value_must_be_finite(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and not value.is_finite():
            raise ValueError("value must be finite")
        return value


class ProductionRevisionResponse(TimestampResponse):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    record_id: UUID
    actor_id: UUID
    reason: str
    before_state: dict[str, object]
    after_state: dict[str, object]
    corrected_at: datetime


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


class BreakdownResponse(TimestampResponse):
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
    related_breakdown_id: UUID | None = None


class ShiftReportResponse(TimestampResponse):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    author_id: UUID
    shift_name: str
    shift_started_at: datetime
    shift_ended_at: datetime
    summary: str
    pending_actions: str
    related_breakdown_id: UUID | None
    submitted_at: datetime
    acknowledged_at: datetime | None
