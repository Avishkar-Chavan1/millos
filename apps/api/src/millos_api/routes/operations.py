from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from millos_api.database import get_db
from millos_api.dependencies import (
    ENGINEERING,
    MAINTENANCE,
    PRODUCTION_ENTRY,
    PRODUCTION_REVIEW,
    MillContext,
    get_context,
    oauth2_scheme,
    require_roles,
)
from millos_api.models import (
    AuditLog,
    Breakdown,
    Department,
    Equipment,
    Membership,
    ProductionRecord,
    ProductionRecordRevision,
    ShiftReport,
    Tenant,
)
from millos_api.schemas import (
    BreakdownCreate,
    BreakdownResponse,
    BreakdownUpdate,
    DepartmentCreate,
    DepartmentResponse,
    DispositionReason,
    EquipmentCreate,
    EquipmentResponse,
    ProductionCorrection,
    ProductionCreate,
    ProductionResponse,
    ProductionRevisionResponse,
    ShiftReportCreate,
    ShiftReportResponse,
    TenantResponse,
)
from millos_api.security import decode_access_token

router = APIRouter(tags=["mill operations"])


def _audit(
    db: Session, context: MillContext, action: str, entity_type: str, entity_id: UUID
) -> None:
    db.add(
        AuditLog(
            tenant_id=context.tenant_id,
            actor_id=context.user.id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
        )
    )


def _production_state(record: ProductionRecord) -> dict[str, object]:
    return {
        "metric_key": record.metric_key,
        "value": str(record.value),
        "unit": record.unit,
        "shift_label": record.shift_label,
        "event_at": record.event_at.isoformat(),
        "department_id": str(record.department_id) if record.department_id else None,
        "notes": record.notes,
        "approval_status": record.approval_status,
        "approved_by": str(record.approved_by) if record.approved_by else None,
        "approved_at": record.approved_at.isoformat() if record.approved_at else None,
        "voided_at": record.voided_at.isoformat() if record.voided_at else None,
        "voided_by": str(record.voided_by) if record.voided_by else None,
        "void_reason": record.void_reason,
    }


@router.get("/tenants", response_model=list[TenantResponse])
def list_tenants(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    user_id = decode_access_token(token)
    if db.bind is not None and db.bind.dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('millos.user_id', :user_id, true)"), {"user_id": str(user_id)}
        )
    memberships = db.scalars(
        select(Membership).where(Membership.user_id == user_id, Membership.is_active.is_(True))
    ).all()
    by_id = {m.tenant_id: m.role for m in memberships}
    tenants = db.scalars(select(Tenant).where(Tenant.id.in_(by_id))).all()
    return [
        TenantResponse(id=t.id, name=t.name, timezone=t.timezone, role=by_id[t.id]) for t in tenants
    ]


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    context: MillContext = Depends(require_roles(*ENGINEERING)),
    db: Session = Depends(get_db),
):
    department = Department(tenant_id=context.tenant_id, name=payload.name.strip())
    db.add(department)
    try:
        db.flush()
        _audit(db, context, "department.created", "department", department.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Department name is already in use") from exc
    return department


@router.get("/departments", response_model=list[DepartmentResponse])
def list_departments(context: MillContext = Depends(get_context), db: Session = Depends(get_db)):
    return db.scalars(
        select(Department)
        .where(Department.tenant_id == context.tenant_id)
        .order_by(Department.name)
    ).all()


@router.post("/equipment", response_model=EquipmentResponse, status_code=status.HTTP_201_CREATED)
def create_equipment(
    payload: EquipmentCreate,
    context: MillContext = Depends(require_roles(*ENGINEERING)),
    db: Session = Depends(get_db),
):
    if (
        payload.department_id is not None
        and db.scalar(
            select(Department.id).where(
                Department.id == payload.department_id, Department.tenant_id == context.tenant_id
            )
        )
        is None
    ):
        raise HTTPException(status_code=404, detail="Department not found")
    item = Equipment(
        tenant_id=context.tenant_id,
        department_id=payload.department_id,
        tag=payload.tag.strip(),
        name=payload.name.strip(),
        category=payload.category.strip(),
    )
    db.add(item)
    try:
        db.flush()
        _audit(db, context, "equipment.created", "equipment", item.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Equipment tag is already in use") from exc
    return item


@router.get("/equipment", response_model=list[EquipmentResponse])
def list_equipment(
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
    record_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
):
    return db.scalars(
        select(Equipment)
        .where(Equipment.tenant_id == context.tenant_id)
        .where(Equipment.id == record_id if record_id else True)
        .order_by(Equipment.tag)
        .limit(limit)
    ).all()


@router.post("/equipment/{equipment_id}/archive", response_model=EquipmentResponse)
def archive_equipment(
    equipment_id: UUID,
    payload: DispositionReason,
    context: MillContext = Depends(require_roles(*ENGINEERING)),
    db: Session = Depends(get_db),
):
    item = db.scalar(
        select(Equipment)
        .where(Equipment.id == equipment_id, Equipment.tenant_id == context.tenant_id)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Equipment not found")
    if item.status == "archived":
        raise HTTPException(status_code=409, detail="Equipment is already archived")
    has_open_breakdown = db.scalar(
        select(Breakdown.id).where(
            Breakdown.tenant_id == context.tenant_id,
            Breakdown.equipment_id == item.id,
            Breakdown.status != "resolved",
        )
    )
    if has_open_breakdown is not None:
        raise HTTPException(status_code=409, detail="Resolve open breakdowns before archiving")
    item.status = "archived"
    item.archived_at = datetime.now(UTC)
    item.archived_by = context.user.id
    item.archive_reason = payload.reason
    _audit(db, context, "equipment.archived", "equipment", item.id)
    db.commit()
    return item


@router.post(
    "/production-records", response_model=ProductionResponse, status_code=status.HTTP_201_CREATED
)
def create_production_record(
    payload: ProductionCreate,
    context: MillContext = Depends(require_roles(*PRODUCTION_ENTRY)),
    db: Session = Depends(get_db),
):
    if (
        payload.department_id is not None
        and db.scalar(
            select(Department.id).where(
                Department.id == payload.department_id, Department.tenant_id == context.tenant_id
            )
        )
        is None
    ):
        raise HTTPException(status_code=404, detail="Department not found")
    record = ProductionRecord(
        tenant_id=context.tenant_id,
        department_id=payload.department_id,
        metric_key=payload.metric_key.strip(),
        value=payload.value,
        unit=payload.unit.strip(),
        shift_label=payload.shift_label.strip(),
        source="manual",
        event_at=payload.event_at.astimezone(UTC),
        entered_by=context.user.id,
        notes=payload.notes,
    )
    db.add(record)
    db.flush()
    _audit(db, context, "production_record.created", "production_record", record.id)
    db.commit()
    return record


@router.get("/production-records", response_model=list[ProductionResponse])
def list_production_records(
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
):
    return db.scalars(
        select(ProductionRecord)
        .where(ProductionRecord.tenant_id == context.tenant_id)
        .order_by(ProductionRecord.event_at.desc())
        .limit(limit)
    ).all()


@router.post(
    "/production-records/{record_id}/approve", response_model=ProductionResponse
)
def approve_production_record(
    record_id: UUID,
    context: MillContext = Depends(require_roles(*PRODUCTION_REVIEW)),
    db: Session = Depends(get_db),
):
    record = db.scalar(
        select(ProductionRecord)
        .where(
            ProductionRecord.id == record_id,
            ProductionRecord.tenant_id == context.tenant_id,
        )
        .with_for_update()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Production record not found")
    if record.approval_status != "submitted":
        raise HTTPException(status_code=409, detail="Production record is not awaiting review")
    if record.entered_by is None:
        raise HTTPException(status_code=409, detail="Record entry attribution is unavailable")
    if record.entered_by == context.user.id:
        raise HTTPException(status_code=409, detail="A different member must approve this record")
    record.approval_status = "approved"
    record.approved_by = context.user.id
    record.approved_at = datetime.now(UTC)
    _audit(db, context, "production_record.approved", "production_record", record.id)
    db.commit()
    return record


@router.patch("/production-records/{record_id}", response_model=ProductionResponse)
def correct_production_record(
    record_id: UUID,
    payload: ProductionCorrection,
    context: MillContext = Depends(require_roles(*PRODUCTION_REVIEW)),
    db: Session = Depends(get_db),
):
    record = db.scalar(
        select(ProductionRecord)
        .where(
            ProductionRecord.id == record_id,
            ProductionRecord.tenant_id == context.tenant_id,
        )
        .with_for_update()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Production record not found")
    if record.approval_status == "voided":
        raise HTTPException(status_code=409, detail="Voided records cannot be corrected")
    changes = payload.model_dump(exclude_unset=True)
    reason = changes.pop("reason")
    if (
        "department_id" in changes
        and changes["department_id"] is not None
        and db.scalar(
            select(Department.id).where(
                Department.id == changes["department_id"],
                Department.tenant_id == context.tenant_id,
            )
        )
        is None
    ):
        raise HTTPException(status_code=404, detail="Department not found")

    before_state = _production_state(record)
    if changes.get("event_at") is not None:
        changes["event_at"] = changes["event_at"].astimezone(UTC)
    for key, value in changes.items():
        setattr(record, key, value)
    record.approval_status = "submitted"
    record.approved_by = None
    record.approved_at = None
    revision = ProductionRecordRevision(
        tenant_id=context.tenant_id,
        record_id=record.id,
        actor_id=context.user.id,
        reason=reason,
        before_state=before_state,
        after_state=_production_state(record),
    )
    db.add(revision)
    _audit(db, context, "production_record.corrected", "production_record", record.id)
    db.commit()
    return record


@router.post("/production-records/{record_id}/void", response_model=ProductionResponse)
def void_production_record(
    record_id: UUID,
    payload: DispositionReason,
    context: MillContext = Depends(require_roles(*PRODUCTION_REVIEW)),
    db: Session = Depends(get_db),
):
    record = db.scalar(
        select(ProductionRecord)
        .where(ProductionRecord.id == record_id, ProductionRecord.tenant_id == context.tenant_id)
        .with_for_update()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Production record not found")
    if record.approval_status == "voided":
        raise HTTPException(status_code=409, detail="Production record is already voided")
    before_state = _production_state(record)
    record.approval_status = "voided"
    record.voided_at = datetime.now(UTC)
    record.voided_by = context.user.id
    record.void_reason = payload.reason
    db.add(
        ProductionRecordRevision(
            tenant_id=context.tenant_id,
            record_id=record.id,
            actor_id=context.user.id,
            reason=payload.reason,
            before_state=before_state,
            after_state=_production_state(record),
        )
    )
    _audit(db, context, "production_record.voided", "production_record", record.id)
    db.commit()
    return record


@router.get(
    "/production-records/{record_id}/revisions",
    response_model=list[ProductionRevisionResponse],
)
def list_production_record_revisions(
    record_id: UUID,
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
):
    if (
        db.scalar(
            select(ProductionRecord.id).where(
                ProductionRecord.id == record_id,
                ProductionRecord.tenant_id == context.tenant_id,
            )
        )
        is None
    ):
        raise HTTPException(status_code=404, detail="Production record not found")
    return db.scalars(
        select(ProductionRecordRevision)
        .where(
            ProductionRecordRevision.record_id == record_id,
            ProductionRecordRevision.tenant_id == context.tenant_id,
        )
        .order_by(ProductionRecordRevision.corrected_at)
    ).all()


@router.post("/breakdowns", response_model=BreakdownResponse, status_code=status.HTTP_201_CREATED)
def create_breakdown(
    payload: BreakdownCreate,
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
):
    if (
        db.scalar(
            select(Equipment.id).where(
                Equipment.id == payload.equipment_id,
                Equipment.tenant_id == context.tenant_id,
                Equipment.status != "archived",
            )
        )
        is None
    ):
        raise HTTPException(status_code=404, detail="Equipment not found")
    breakdown = Breakdown(
        tenant_id=context.tenant_id,
        equipment_id=payload.equipment_id,
        reported_by=context.user.id,
        category=payload.category.strip(),
        started_at=payload.started_at.astimezone(UTC) if payload.started_at is not None else None,
        notes=payload.notes,
    )
    db.add(breakdown)
    db.flush()
    _audit(db, context, "breakdown.reported", "breakdown", breakdown.id)
    db.commit()
    return breakdown


@router.get("/breakdowns", response_model=list[BreakdownResponse])
def list_breakdowns(
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
    record_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
):
    return db.scalars(
        select(Breakdown)
        .where(Breakdown.tenant_id == context.tenant_id)
        .where(Breakdown.id == record_id if record_id else True)
        .order_by(Breakdown.reported_at.desc())
        .limit(limit)
    ).all()


@router.patch("/breakdowns/{breakdown_id}", response_model=BreakdownResponse)
def update_breakdown(
    breakdown_id: UUID,
    payload: BreakdownUpdate,
    context: MillContext = Depends(require_roles(*MAINTENANCE)),
    db: Session = Depends(get_db),
):
    breakdown = db.scalar(
        select(Breakdown).where(
            Breakdown.id == breakdown_id, Breakdown.tenant_id == context.tenant_id
        )
    )
    if breakdown is None:
        raise HTTPException(status_code=404, detail="Breakdown not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("assigned_to") is not None:
        from millos_api.models import Membership

        assigned = db.scalar(
            select(Membership.id).where(
                Membership.user_id == changes["assigned_to"],
                Membership.tenant_id == context.tenant_id,
                Membership.is_active.is_(True),
            )
        )
        if assigned is None:
            raise HTTPException(status_code=404, detail="Assignee not found")
    ended_at = changes.get("ended_at", breakdown.ended_at)
    if ended_at is not None:
        if ended_at.tzinfo is None:
            ended_at = ended_at.replace(tzinfo=UTC)
        else:
            ended_at = ended_at.astimezone(UTC)
        if "ended_at" in changes:
            changes["ended_at"] = ended_at
        if breakdown.started_at is not None:
            started_at = breakdown.started_at
            if started_at.tzinfo is None:
                started_at = started_at.replace(tzinfo=UTC)
            else:
                started_at = started_at.astimezone(UTC)
            if ended_at <= started_at:
                raise HTTPException(status_code=422, detail="ended_at must be after started_at")
    if changes.get("status", breakdown.status) == "resolved":
        if ended_at is None:
            raise HTTPException(status_code=422, detail="ended_at is required when resolving")
        if changes.get("resolution_notes", breakdown.resolution_notes) is None:
            raise HTTPException(
                status_code=422, detail="resolution_notes are required when resolving"
            )
    for key, value in changes.items():
        setattr(breakdown, key, value)
    db.add(breakdown)
    _audit(db, context, "breakdown.updated", "breakdown", breakdown.id)
    db.commit()
    return breakdown


@router.post(
    "/shift-reports", response_model=ShiftReportResponse, status_code=status.HTTP_201_CREATED
)
def create_shift_report(
    payload: ShiftReportCreate,
    context: MillContext = Depends(require_roles(*PRODUCTION_ENTRY)),
    db: Session = Depends(get_db),
):
    if payload.shift_started_at.tzinfo is None or payload.shift_ended_at.tzinfo is None:
        raise HTTPException(
            status_code=422, detail="Shift timestamps must include timezone offsets"
        )
    if payload.shift_ended_at <= payload.shift_started_at:
        raise HTTPException(status_code=422, detail="Shift end must follow shift start")
    if payload.related_breakdown_id is not None and db.scalar(
        select(Breakdown.id).where(
            Breakdown.id == payload.related_breakdown_id,
            Breakdown.tenant_id == context.tenant_id,
        )
    ) is None:
        raise HTTPException(status_code=404, detail="Breakdown not found")
    report = ShiftReport(
        tenant_id=context.tenant_id,
        author_id=context.user.id,
        **payload.model_dump(exclude={"shift_started_at", "shift_ended_at"}),
        shift_started_at=payload.shift_started_at.astimezone(UTC),
        shift_ended_at=payload.shift_ended_at.astimezone(UTC),
    )
    db.add(report)
    db.flush()
    _audit(db, context, "shift_report.created", "shift_report", report.id)
    db.commit()
    return report


@router.get("/shift-reports", response_model=list[ShiftReportResponse])
def list_shift_reports(
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
    record_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
):
    return db.scalars(
        select(ShiftReport)
        .where(ShiftReport.tenant_id == context.tenant_id)
        .where(ShiftReport.id == record_id if record_id else True)
        .order_by(ShiftReport.submitted_at.desc())
        .limit(limit)
    ).all()


@router.post("/shift-reports/{report_id}/acknowledge", response_model=ShiftReportResponse)
def acknowledge_shift_report(
    report_id: UUID,
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
):
    report = db.scalar(
        select(ShiftReport).where(
            ShiftReport.id == report_id, ShiftReport.tenant_id == context.tenant_id
        )
    )
    if report is None:
        raise HTTPException(status_code=404, detail="Shift report not found")
    if report.acknowledged_at is None:
        report.acknowledged_at = datetime.now(UTC)
        db.add(report)
        _audit(db, context, "shift_report.acknowledged", "shift_report", report.id)
        db.commit()
    return report


@router.get("/dashboard/overview")
def dashboard_overview(context: MillContext = Depends(get_context), db: Session = Depends(get_db)):
    now = datetime.now(UTC)
    equipment_count = (
        db.scalar(
            select(func.count())
            .select_from(Equipment)
            .where(Equipment.tenant_id == context.tenant_id, Equipment.status != "archived")
        )
        or 0
    )
    open_breakdowns = (
        db.scalar(
            select(func.count())
            .select_from(Breakdown)
            .where(Breakdown.tenant_id == context.tenant_id, Breakdown.status != "resolved")
        )
        or 0
    )
    latest_production = db.scalar(
        select(func.max(ProductionRecord.received_at)).where(
            ProductionRecord.tenant_id == context.tenant_id,
            ProductionRecord.approval_status != "voided",
        )
    )
    latest_shift = db.scalar(
        select(func.max(ShiftReport.submitted_at)).where(ShiftReport.tenant_id == context.tenant_id)
    )
    return {
        "as_of": now,
        "tenant_id": context.tenant_id,
        "data_status": "available"
        if equipment_count or open_breakdowns or latest_production or latest_shift
        else "empty",
        "equipment_count": equipment_count,
        "open_breakdowns": open_breakdowns,
        "latest_production_received_at": latest_production,
        "latest_shift_report_submitted_at": latest_shift,
        "metrics": [],
        "note": "Production KPIs require mill-approved metric definitions and targets.",
    }
