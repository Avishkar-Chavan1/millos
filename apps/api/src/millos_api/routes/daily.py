"""Saved, shift-window operational overview. No telemetry or official accounting."""

from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from millos_api.database import get_db
from millos_api.dependencies import PRODUCTION_ENTRY, MillContext, get_context, require_roles
from millos_api.models import AuditLog, Breakdown, Equipment, ProductionRecord, ShiftReport, Tenant

router = APIRouter(prefix="/daily", tags=["daily mill view"])

STAGES = (
    ("intake", "Cane intake", "cane_received_t", "t"),
    ("extraction", "Juice extraction", "cane_crushed_t", "t"),
    ("clarification", "Juice clarification", "clear_juice_ph", "pH"),
    ("evaporation", "Evaporation", "syrup_brix", "°Bx"),
    ("crystallization", "Crystallization", "pan_strikes", "count"),
    ("centrifugation", "Centrifugation", "centrifuge_cycles", "count"),
    ("packing", "Drying & packing", "finished_sugar_t", "t"),
)
METRICS = {key: (stage, unit) for stage, _label, key, unit in STAGES}


def aware(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def timezone(db: Session, tenant_id: UUID) -> ZoneInfo:
    name = db.scalar(select(Tenant.timezone).where(Tenant.id == tenant_id)) or "Asia/Kolkata"
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(status_code=422, detail="Mill reporting timezone is invalid") from exc


def shift_or_404(db: Session, context: MillContext, shift_id: UUID) -> ShiftReport:
    shift = db.scalar(
        select(ShiftReport).where(
            ShiftReport.id == shift_id, ShiftReport.tenant_id == context.tenant_id
        )
    )
    if shift is None:
        raise HTTPException(status_code=404, detail="Shift report not found")
    return shift


@router.get("/shifts")
def shifts(
    day: date | None = Query(None),
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
):
    tz = timezone(db, context.tenant_id)
    day = day or datetime.now(tz).date()
    start = datetime.combine(day, time.min, tzinfo=tz).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=tz).astimezone(UTC)
    reports = db.scalars(
        select(ShiftReport)
        .where(
            ShiftReport.tenant_id == context.tenant_id,
            ShiftReport.shift_started_at >= start,
            ShiftReport.shift_started_at < end,
        )
        .order_by(ShiftReport.shift_started_at)
    ).all()
    return {
        "day": day,
        "timezone": str(tz),
        "shifts": [
            {
                "id": str(row.id),
                "name": row.shift_name,
                "started_at": aware(row.shift_started_at).isoformat(),
                "ended_at": aware(row.shift_ended_at).isoformat(),
            }
            for row in reports
        ],
    }


class ReadingCreate(BaseModel):
    shift_id: UUID
    metric_key: str
    value: Decimal = Field(ge=0, max_digits=18, decimal_places=6)
    event_at: datetime
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("value")
    @classmethod
    def finite(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("value must be finite")
        return value


@router.post("/readings", status_code=status.HTTP_201_CREATED)
def create_reading(
    payload: ReadingCreate,
    context: MillContext = Depends(require_roles(*PRODUCTION_ENTRY)),
    db: Session = Depends(get_db),
):
    shift = shift_or_404(db, context, payload.shift_id)
    if payload.metric_key not in METRICS:
        raise HTTPException(status_code=422, detail="Unknown daily reading metric")
    local = payload.event_at
    if local.tzinfo is None:
        tz = timezone(db, context.tenant_id)
        if (
            local.replace(tzinfo=tz, fold=0).utcoffset()
            != local.replace(tzinfo=tz, fold=1).utcoffset()
        ):
            raise HTTPException(
                status_code=422, detail="Ambiguous or missing local time; supply an offset"
            )
        local = local.replace(tzinfo=tz)
    event = aware(local)
    if not aware(shift.shift_started_at) <= event < aware(shift.shift_ended_at):
        raise HTTPException(status_code=422, detail="Reading time must be within the shift window")
    _stage, unit = METRICS[payload.metric_key]
    if unit == "count" and payload.value != payload.value.to_integral_value():
        raise HTTPException(status_code=422, detail="Enter a whole number for a count")
    record = ProductionRecord(
        tenant_id=context.tenant_id,
        metric_key=payload.metric_key,
        value=payload.value,
        unit=unit,
        shift_label=shift.shift_name,
        source="manual",
        event_at=event,
        entered_by=context.user.id,
        notes=payload.notes,
    )
    db.add(record)
    db.flush()
    db.add(
        AuditLog(
            tenant_id=context.tenant_id,
            actor_id=context.user.id,
            action="daily.reading_created",
            entity_type="production_record",
            entity_id=record.id,
        )
    )
    db.commit()
    return {"id": str(record.id), "metric_key": record.metric_key, "unit": record.unit}


def union_minutes(intervals: list[tuple[datetime, datetime]]) -> int:
    if not intervals:
        return 0
    ordered = sorted(intervals)
    merged: list[list[datetime]] = []
    for start, end in ordered:
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        elif end > merged[-1][1]:
            merged[-1][1] = end
    return round(sum((end - start).total_seconds() for start, end in merged) / 60)


@router.get("/view")
def view(
    shift_id: UUID, context: MillContext = Depends(get_context), db: Session = Depends(get_db)
):
    shift = shift_or_404(db, context, shift_id)
    tz = timezone(db, context.tenant_id)
    start, end = aware(shift.shift_started_at), aware(shift.shift_ended_at)
    records = db.scalars(
        select(ProductionRecord)
        .where(
            ProductionRecord.tenant_id == context.tenant_id,
            ProductionRecord.event_at >= start,
            ProductionRecord.event_at < end,
            ProductionRecord.shift_label == shift.shift_name,
            ProductionRecord.metric_key.in_(METRICS),
            ProductionRecord.voided_at.is_(None),
        )
        .order_by(ProductionRecord.received_at.desc(), ProductionRecord.id.desc())
    ).all()
    by_metric: dict[str, ProductionRecord] = {}
    counts: dict[str, int] = {}
    warnings: list[str] = []
    for row in records:
        if row.value < 0:
            warnings.append(f"{row.metric_key}: negative reading excluded")
            continue
        expected_unit = METRICS[row.metric_key][1]
        if row.unit != expected_unit:
            warnings.append(f"{row.metric_key}: unit {row.unit} does not match {expected_unit}")
            continue
        counts[row.metric_key] = counts.get(row.metric_key, 0) + 1
        by_metric.setdefault(row.metric_key, row)
    for key, count in counts.items():
        if count > 1:
            warnings.append(f"{key}: {count} readings; showing the latest saved entry")
    stages = []
    for stage, label, key, unit in STAGES:
        row = by_metric.get(key)
        stages.append(
            {
                "key": stage,
                "label": label,
                "metric_key": key,
                "value": str(row.value) if row else None,
                "unit": unit,
                "source": row.source if row else None,
                "event_at": aware(row.event_at).isoformat() if row else None,
                "record_id": str(row.id) if row else None,
                "approval_status": row.approval_status if row else None,
                "notes": row.notes if row else None,
            }
        )
    cane = by_metric.get("cane_crushed_t")
    sugar = by_metric.get("finished_sugar_t")
    recovery = (
        str(round(sugar.value / cane.value * 100, 2)) if cane and sugar and cane.value > 0 else None
    )

    breakdowns = db.scalars(
        select(Breakdown)
        .where(
            Breakdown.tenant_id == context.tenant_id,
            Breakdown.started_at.is_not(None),
            Breakdown.started_at < end,
            (Breakdown.ended_at.is_(None) | (Breakdown.ended_at > start)),
        )
        .order_by(Breakdown.started_at)
    ).all()
    intervals = []
    rows = []
    equipment_ids = {b.equipment_id for b in breakdowns}
    equipment = {
        e.id: e
        for e in db.scalars(
            select(Equipment).where(
                Equipment.tenant_id == context.tenant_id,
                Equipment.id.in_(equipment_ids),
            )
        ).all()
    }
    for b in breakdowns:
        b_start = aware(b.started_at)
        b_end = aware(b.ended_at) if b.ended_at else None
        if b_end is not None and b_end <= start:
            continue
        clipped_start = max(start, b_start)
        clipped_end = min(end, b_end) if b_end else None
        if clipped_end and clipped_end > clipped_start:
            intervals.append((clipped_start, clipped_end))
        item = equipment.get(b.equipment_id)
        rows.append(
            {
                "id": str(b.id),
                "category": b.category,
                "status": b.status,
                "notes": b.notes,
                "started_at": b_start.isoformat(),
                "ended_at": b_end.isoformat() if b_end else None,
                "minutes_in_window": round((clipped_end - clipped_start).total_seconds() / 60)
                if clipped_end
                else None,
                "equipment_id": str(item.id) if item else None,
                "equipment_name": f"{item.tag} · {item.name}" if item else None,
                "handover_id": str(shift.id)
                if shift.related_breakdown_id == b.id and shift.pending_actions
                else None,
                "handover_action": shift.pending_actions
                if shift.related_breakdown_id == b.id and shift.pending_actions
                else None,
            }
        )
    if any(row["ended_at"] is None for row in rows):
        warnings.append("Open breakdown time is excluded until an end time is recorded")
    return {
        "shift": {
            "id": str(shift.id),
            "name": shift.shift_name,
            "started_at": start.isoformat(),
            "ended_at": end.isoformat(),
            "timezone": str(tz),
            "summary": shift.summary,
            "pending_actions": shift.pending_actions,
            "is_synthetic": shift.summary.startswith("[SYNTHETIC DEMO]"),
        },
        "stages": stages,
        "latest_saved_at": aware(records[0].received_at).isoformat() if records else None,
        "cane_crushed_t": str(cane.value) if cane else None,
        "finished_sugar_t": str(sugar.value) if sugar else None,
        "reported_recovery_percent": recovery,
        "recorded_downtime_minutes": union_minutes(intervals) if intervals else None,
        "breakdowns": rows,
        "warnings": warnings,
    }
