"""Explicit historical batch replay; never writes into production records."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from millos_api.biomass import dataset
from millos_api.database import get_db
from millos_api.dependencies import MillContext, get_context
from millos_api.models import AuditLog, ReplaySession

router = APIRouter(prefix="/replay", tags=["historical replay"])


class Settings(BaseModel):
    drop_every: Literal[0, 5] = 0
    dry_matter_low: float = Field(default=40, ge=0, le=100, allow_inf_nan=False)
    dry_matter_high: float = Field(default=65, ge=0, le=100, allow_inf_nan=False)

    @model_validator(mode="after")
    def ordered(self):
        if self.dry_matter_low >= self.dry_matter_high:
            raise ValueError("Lower test threshold must be less than upper threshold")
        return self


class Advance(BaseModel):
    expected_position: int = Field(ge=0, le=10000)


def scoped(context):
    return select(ReplaySession).where(
        ReplaySession.tenant_id == context.tenant_id, ReplaySession.created_by == context.user.id
    )


def find_session(session_id, context, db):
    row = db.scalar(scoped(context).where(ReplaySession.id == session_id))
    if row is None:
        raise HTTPException(404, "Replay session not found")
    return row


def render(row, source):
    if row.dataset_hash != source["sha256"]:
        raise HTTPException(409, "Source version changed. Create a new replay session.")
    events = []
    for receipt in row.receipts:
        sample = source["rows"][receipt["index"]]
        dropped = receipt["dropped"]
        value = sample["values"]["dry_matter"]
        alert = (
            not dropped
            and value is not None
            and not row.settings["dry_matter_low"] <= value <= row.settings["dry_matter_high"]
        )
        events.append(
            {
                **sample,
                **receipt,
                "values": {k: None for k in sample["values"]} if dropped else sample["values"],
                "test_alert": alert,
                "delivery": "Test drop" if dropped else "Received",
            }
        )
    return {
        "id": str(row.id),
        "mode": "historical_replay",
        "position": row.position,
        "total": source["total_rows"],
        "complete": row.position >= source["total_rows"],
        "settings": row.settings,
        "events": events,
        "received": sum(not r["dropped"] for r in row.receipts),
        "dropped": sum(r["dropped"] for r in row.receipts),
    }


@router.get("/dataset")
def get_dataset(_context: MillContext = Depends(get_context)):
    return dataset()


@router.get("/sessions/latest")
def latest(context: MillContext = Depends(get_context), db: Session = Depends(get_db)):
    row = db.scalar(
        scoped(context).order_by(ReplaySession.created_at.desc(), ReplaySession.id.desc()).limit(1)
    )
    return render(row, dataset()) if row else None


@router.post("/sessions", status_code=201)
def create(
    payload: Settings, context: MillContext = Depends(get_context), db: Session = Depends(get_db)
):
    source = dataset()
    row = ReplaySession(
        tenant_id=context.tenant_id,
        created_by=context.user.id,
        dataset_hash=source["sha256"],
        settings=payload.model_dump(),
    )
    db.add(row)
    db.flush()
    db.add(
        AuditLog(
            tenant_id=context.tenant_id,
            actor_id=context.user.id,
            action="replay.created",
            entity_type="replay_session",
            entity_id=row.id,
        )
    )
    db.commit()
    return render(row, source)


@router.get("/sessions/{session_id}")
def get_session(
    session_id: UUID, context: MillContext = Depends(get_context), db: Session = Depends(get_db)
):
    return render(find_session(session_id, context, db), dataset())


@router.post("/sessions/{session_id}/advance")
def advance(
    session_id: UUID,
    payload: Advance,
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
):
    row = find_session(session_id, context, db)
    source = dataset()
    result = render(row, source)
    if payload.expected_position > row.position:
        raise HTTPException(409, "Replay position is ahead of the server. Reload the session.")
    if payload.expected_position < row.position or result["complete"]:
        return result  # A retry of a delivered step must not advance again.
    receipts = [
        *row.receipts,
        {
            "index": row.position,
            "received_at": datetime.now(UTC).isoformat(),
            "dropped": bool(
                row.settings["drop_every"] and (row.position + 1) % row.settings["drop_every"] == 0
            ),
        },
    ]
    # Compare-and-swap makes concurrent retries safe on PostgreSQL and SQLite.
    db.execute(
        update(ReplaySession)
        .where(
            ReplaySession.id == row.id,
            ReplaySession.tenant_id == context.tenant_id,
            ReplaySession.created_by == context.user.id,
            ReplaySession.position == payload.expected_position,
        )
        .values(position=payload.expected_position + 1, receipts=receipts),
        execution_options={"synchronize_session": False},
    )
    db.commit()
    db.refresh(row)
    return render(row, source)
