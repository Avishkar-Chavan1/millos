"""Tenant-scoped imports and read-only gateway ingestion."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import AwareDatetime, BaseModel, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from millos_api.database import get_db
from millos_api.dependencies import OWNER_MANAGER, MillContext, get_context, require_roles
from millos_api.importing import ImportInput, Upload, normalized, preview, read_table
from millos_api.models import (
    AuditLog,
    DataImport,
    Gateway,
    TagMapping,
    TelemetrySample,
    Tenant,
)
from millos_api.routes.process import CATALOG

router = APIRouter(prefix="/connections", tags=["data connections"])
admin = require_roles(*OWNER_MANAGER)


def audit(db, context, action, entity):
    db.add(
        AuditLog(
            tenant_id=context.tenant_id,
            actor_id=context.user.id,
            action=action,
            entity_type=entity.__tablename__,
            entity_id=entity.id,
        )
    )


@router.get("/catalog")
def catalog(context: MillContext = Depends(get_context)):
    return list(CATALOG.values())


@router.post("/inspect")
def inspect_file(payload: Upload, context: MillContext = Depends(admin)):
    _, headers, rows = read_table(payload)
    return {"headers": headers, "rows": rows[:5], "row_count": len(rows)}


@router.get("/template")
def import_template(context: MillContext = Depends(get_context)):
    # One common timestamp, using the API clock rather than a potentially fast browser clock.
    at = (datetime.now(UTC) - timedelta(minutes=1)).replace(microsecond=0).isoformat()
    return {
        "filename": "millos-readings.csv",
        "csv": (
            f"timestamp,metric_key,value,unit\n{at},cane_rate,250,t/h\n{at},power_generated,18,MW\n"
        ),
    }


@router.post("/imports/preview")
def preview_file(
    payload: ImportInput, context: MillContext = Depends(admin), db: Session = Depends(get_db)
):
    now = datetime.now(UTC)
    checksum, rows, errors = preview(payload, now)
    item = DataImport(
        tenant_id=context.tenant_id,
        created_by=context.user.id,
        filename=payload.filename,
        checksum=checksum,
        rows=rows,
        errors=errors,
    )
    db.add(item)
    db.flush()
    audit(db, context, "import.preview", item)
    db.commit()
    return {
        "id": item.id,
        "count": len(rows),
        "rows": rows[:30],
        "errors": errors,
        "checksum": checksum,
        "server_time": now.isoformat(),
    }


def save_samples(db, tenant_id, mode, source, source_id, readings):
    # Serialize all ingestion for a mill, including concurrent retried requests.
    db.scalar(select(Tenant).where(Tenant.id == tenant_id).with_for_update())
    inserted, duplicates = 0, 0
    for r in readings:
        at = datetime.fromisoformat(r["event_at"]).astimezone(UTC)
        existing = db.scalar(
            select(TelemetrySample).where(
                TelemetrySample.tenant_id == tenant_id,
                TelemetrySample.mode == mode,
                TelemetrySample.metric_key == r["metric_key"],
                TelemetrySample.event_at == at,
            )
        )
        if existing:
            value = float(existing.value) if existing.value is not None else None
            if (
                value != r["value"]
                or existing.unit != r["unit"]
                or existing.quality != r["quality"]
            ):
                raise HTTPException(
                    409, "Conflicting measurement at an existing metric/timestamp; nothing saved"
                )
            duplicates += 1
            continue
        source_at = r.get("source_at")
        db.add(
            TelemetrySample(
                tenant_id=tenant_id,
                mode=mode,
                source=source,
                source_id=source_id,
                metric_key=r["metric_key"],
                event_at=at,
                value=r["value"],
                unit=r["unit"],
                quality=r["quality"],
                source_at=datetime.fromisoformat(source_at) if source_at else None,
            )
        )
        db.flush()
        inserted += 1
    return {"inserted": inserted, "duplicates": duplicates}


@router.post("/imports/{import_id}/commit")
def commit_import(
    import_id: UUID, context: MillContext = Depends(admin), db: Session = Depends(get_db)
):
    db.scalar(select(Tenant).where(Tenant.id == context.tenant_id).with_for_update())
    item = db.scalar(
        select(DataImport)
        .where(DataImport.id == import_id, DataImport.tenant_id == context.tenant_id)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(404, "Import not found")
    if item.result is not None:
        return item.result
    if item.errors:
        raise HTTPException(
            422, "Correct every validation error and preview again before importing"
        )
    result = save_samples(db, context.tenant_id, "recorded", "import", item.id, item.rows)
    item.result = result
    audit(db, context, "import.committed", item)
    db.commit()
    return result


@router.get("/imports")
def imports(context: MillContext = Depends(get_context), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(DataImport)
        .where(DataImport.tenant_id == context.tenant_id)
        .order_by(DataImport.created_at.desc())
        .limit(30)
    )
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "created_at": r.created_at,
            "count": len(r.rows),
            "errors": len(r.errors),
            "result": r.result,
            "checksum": r.checksum,
        }
        for r in rows
    ]


class GatewayInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    mode: Literal["recorded", "test"] = "test"
    metric_keys: list[str] = Field(min_length=1, max_length=27)


@router.post("/gateways")
def create_gateway(
    payload: GatewayInput, context: MillContext = Depends(admin), db: Session = Depends(get_db)
):
    if any(k not in CATALOG for k in payload.metric_keys):
        raise HTTPException(422, "Unknown metric")
    secret = secrets.token_urlsafe(32)
    item = Gateway(
        tenant_id=context.tenant_id,
        created_by=context.user.id,
        token_hash=hashlib.sha256(secret.encode()).hexdigest(),
        **payload.model_dump(),
    )
    db.add(item)
    db.flush()
    audit(db, context, "gateway.created", item)
    db.commit()
    return {
        "id": item.id,
        "tenant_id": item.tenant_id,
        "token": f"{item.id}.{secret}",
        "mode": item.mode,
        "metric_keys": item.metric_keys,
    }


@router.get("/gateways")
def gateways(context: MillContext = Depends(get_context), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Gateway)
        .where(Gateway.tenant_id == context.tenant_id)
        .order_by(Gateway.created_at.desc())
        .limit(100)
    )
    return [
        {
            "id": r.id,
            "name": r.name,
            "mode": r.mode,
            "metric_keys": r.metric_keys,
            "revoked": r.revoked,
            "last_seen": r.last_seen,
        }
        for r in rows
    ]


class MappingInput(BaseModel):
    source_tag: str = Field(min_length=1, max_length=500)
    metric_key: str
    source_unit: str = Field(min_length=1, max_length=40)
    scale: float = Field(default=1, ge=0.00000001, le=100000000)
    offset: float = Field(default=0, ge=-100000000, le=100000000)
    minimum: float | None = None
    maximum: float | None = None
    sampling_seconds: int = Field(default=5, ge=1, le=3600)
    enabled: bool = True

    @model_validator(mode="after")
    def valid_range(self):
        if self.minimum is not None and self.maximum is not None and self.minimum >= self.maximum:
            raise ValueError("Minimum must be below maximum")
        return self


@router.get("/gateways/{gateway_id}/mappings")
def mappings(
    gateway_id: UUID, context: MillContext = Depends(get_context), db: Session = Depends(get_db)
):
    gateway = db.scalar(
        select(Gateway).where(Gateway.id == gateway_id, Gateway.tenant_id == context.tenant_id)
    )
    if gateway is None:
        raise HTTPException(404, "Gateway not found")
    rows = db.scalars(
        select(TagMapping)
        .where(TagMapping.tenant_id == context.tenant_id, TagMapping.gateway_id == gateway_id)
        .order_by(TagMapping.source_tag)
    ).all()
    return [
        {
            "id": r.id,
            "source_tag": r.source_tag,
            "section": r.section,
            "metric_key": r.metric_key,
            "source_unit": r.source_unit,
            "target_unit": r.target_unit,
            "scale": r.scale,
            "offset": r.offset,
            "minimum": r.minimum,
            "maximum": r.maximum,
            "sampling_seconds": r.sampling_seconds,
            "enabled": r.enabled,
        }
        for r in rows
    ]


@router.post("/gateways/{gateway_id}/mappings")
def save_mapping(
    gateway_id: UUID,
    payload: MappingInput,
    context: MillContext = Depends(admin),
    db: Session = Depends(get_db),
):
    gateway = db.scalar(
        select(Gateway).where(Gateway.id == gateway_id, Gateway.tenant_id == context.tenant_id)
    )
    if gateway is None:
        raise HTTPException(404, "Gateway not found")
    metric = CATALOG.get(payload.metric_key)
    if metric is None or payload.metric_key not in gateway.metric_keys:
        raise HTTPException(422, "Metric is not authorized for this gateway")
    row = db.scalar(
        select(TagMapping).where(
            TagMapping.tenant_id == context.tenant_id,
            TagMapping.gateway_id == gateway_id,
            TagMapping.source_tag == payload.source_tag,
        )
    )
    if row is None:
        row = TagMapping(
            tenant_id=context.tenant_id, gateway_id=gateway_id, source_tag=payload.source_tag
        )
        db.add(row)
    for key, value in payload.model_dump(exclude={"source_tag"}).items():
        setattr(row, key, value)
    row.section = metric["stage"]
    row.target_unit = metric["unit"]
    row.data_type = "number"
    db.flush()
    audit(db, context, "tag_mapping.saved", row)
    db.commit()
    return {
        "id": row.id,
        "source_tag": row.source_tag,
        "metric_key": row.metric_key,
        "target_unit": row.target_unit,
    }


@router.post("/gateways/{gateway_id}/revoke")
def revoke(gateway_id: UUID, context: MillContext = Depends(admin), db: Session = Depends(get_db)):
    item = db.scalar(
        select(Gateway)
        .where(Gateway.id == gateway_id, Gateway.tenant_id == context.tenant_id)
        .with_for_update()
    )
    if item is None:
        raise HTTPException(404, "Gateway not found")
    item.revoked = True
    audit(db, context, "gateway.revoked", item)
    db.commit()
    return {"revoked": True}


def device_context(
    authorization: str = Header(),
    mill: UUID = Header(alias="X-Mill-ID"),
    db: Session = Depends(get_db),
):
    try:
        scheme, token = authorization.split(" ", 1)
        identifier, secret = token.split(".", 1)
        identifier = UUID(identifier)
        if scheme.lower() != "bearer":
            raise ValueError()
    except ValueError:
        raise HTTPException(401, "Invalid gateway credential") from None
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT set_config('millos.tenant_id', :id, true)"), {"id": str(mill)})
    gateway = db.scalar(
        select(Gateway).where(Gateway.id == identifier, Gateway.tenant_id == mill).with_for_update()
    )
    if (
        gateway is None
        or gateway.revoked
        or not secrets.compare_digest(
            gateway.token_hash, hashlib.sha256(secret.encode()).hexdigest()
        )
    ):
        raise HTTPException(401, "Invalid gateway credential")
    tenant = db.get(Tenant, mill)
    if tenant is None or tenant.status != "active":
        raise HTTPException(403, "Mill is unavailable")
    return gateway


class Reading(BaseModel):
    metric_key: str
    value: float | None = Field(default=None, allow_inf_nan=False)
    unit: str = Field(max_length=40)
    event_at: AwareDatetime
    source_at: AwareDatetime | None = None
    quality: Literal["good", "bad", "uncertain"] = "good"

    @model_validator(mode="after")
    def validate_reading(self):
        if self.metric_key not in CATALOG or self.unit != CATALOG[self.metric_key]["unit"]:
            raise ValueError("Unknown metric or noncanonical unit")
        now = datetime.now(UTC)
        if self.event_at.year < 2000 or self.event_at > now + timedelta(minutes=5):
            raise ValueError("Invalid observation time")
        if self.source_at and (
            self.source_at.year < 2000 or self.source_at > now + timedelta(minutes=5)
        ):
            raise ValueError("Invalid source time")
        if self.quality == "good":
            self.value, _ = normalized(self.metric_key, self.value, self.unit)
        else:
            self.value = None
        return self


class Delivery(BaseModel):
    mode: Literal["recorded", "test"]
    readings: list[Reading] = Field(min_length=1, max_length=500)


@router.post("/ingest")
def ingest(
    payload: Delivery, gateway: Gateway = Depends(device_context), db: Session = Depends(get_db)
):
    if payload.mode != gateway.mode or any(
        r.metric_key not in gateway.metric_keys for r in payload.readings
    ):
        raise HTTPException(403, "Gateway mode or metric is outside its authorization")
    result = save_samples(
        db,
        gateway.tenant_id,
        gateway.mode,
        "gateway",
        gateway.id,
        [r.model_dump(mode="json") for r in payload.readings],
    )
    gateway.last_seen = datetime.now(UTC)
    db.commit()
    return result
