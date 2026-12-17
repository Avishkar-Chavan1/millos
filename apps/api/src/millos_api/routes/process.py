"""Read-only process monitoring and explicitly synthetic demonstration history."""

import math
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from millos_api.database import get_db
from millos_api.dependencies import OWNER_MANAGER, MillContext, get_context, require_roles
from millos_api.models import AuditLog, ProcessTarget, ProductionRecord, TelemetrySample, Tenant

router = APIRouter(prefix="/process", tags=["process monitoring"])
# key, label, stage, unit, nominal, lower target, upper target
METRICS = [
    ("cane_rate", "Cane throughput", "milling", "t/h", 250, 230, 280),
    ("sugar_rate", "Sugar production", "crystallization", "t/h", 27, 25, 32),
    ("extraction", "Pol extraction", "milling", "%", 96, 95, 99),
    ("bagasse_rate", "Bagasse", "milling", "t/h", 75, 65, 85),
    ("imbibition", "Imbibition water", "milling", "t/h", 65, 55, 75),
    ("juice_rate", "Mixed juice", "clarification", "t/h", 240, 220, 270),
    ("clear_juice_rate", "Clarified juice", "clarification", "t/h", 230, 210, 260),
    ("syrup_rate", "Syrup flow", "evaporation", "t/h", 40, 35, 45),
    ("juice_ph", "Clear juice pH", "clarification", "pH", 7.1, 6.8, 7.4),
    ("mud_rate", "Filter cake", "clarification", "t/h", 10, 7, 13),
    ("syrup_brix", "Syrup concentration", "evaporation", "°Bx", 65, 62, 68),
    ("evaporation_rate", "Evaporated water", "evaporation", "t/h", 190, 175, 210),
    ("steam_rate", "Process steam", "boilers", "t/h", 110, 95, 120),
    ("steam_pressure", "Header pressure", "boilers", "bar", 45, 42, 48),
    ("boiler_efficiency", "Boiler efficiency", "boilers", "%", 78, 75, 85),
    ("fuel_rate", "Bagasse burned", "boilers", "t/h", 55, 45, 65),
    ("fuel_lhv", "Bagasse heating value", "boilers", "kJ/kg", 7500, 6500, 8500),
    ("boiler_steam", "Boiler steam output", "boilers", "t/h", 125, 110, 145),
    ("steam_enthalpy", "Steam enthalpy", "boilers", "kJ/kg", 3200, 3000, 3400),
    ("feedwater_enthalpy", "Feedwater enthalpy", "boilers", "kJ/kg", 630, 500, 700),
    ("pan_vacuum", "Pan vacuum", "crystallization", "kPa abs", 18, 15, 22),
    ("molasses_rate", "Final molasses", "crystallization", "t/h", 10, 8, 12),
    ("power_generated", "Power generated", "power", "MW", 18, 16, 22),
    ("power_used", "Internal power", "power", "MW", 10, 8, 12),
    ("fresh_water", "Fresh water intake", "water", "t/h", 35, 0, 40),
    ("condensate", "Condensate recovered", "water", "t/h", 155, 140, 180),
    ("loss_rate", "Unaccounted mass", "water", "t/h", 3, 0, 4),
]
CATALOG = {
    m[0]: dict(zip(("key", "label", "stage", "unit", "nominal", "low", "high"), m, strict=True))
    for m in METRICS
}


def ratio(numerator, denominator, factor=100):
    return round(numerator / denominator * factor, 3) if denominator > 0 else None


def balances(v):
    def calc(keys, fn):
        return fn() if all(v.get(k) is not None for k in keys) else None

    return {
        "recovery_percent": calc(
            ["sugar_rate", "cane_rate"], lambda: ratio(v["sugar_rate"], v["cane_rate"])
        ),
        "steam_percent_cane": calc(
            ["steam_rate", "cane_rate"], lambda: ratio(v["steam_rate"], v["cane_rate"])
        ),
        "power_export_mw": calc(
            ["power_generated", "power_used"],
            lambda: round(v["power_generated"] - v["power_used"], 3),
        ),
        "mass_residual_tph": calc(
            [
                "cane_rate",
                "imbibition",
                "bagasse_rate",
                "sugar_rate",
                "mud_rate",
                "molasses_rate",
                "evaporation_rate",
                "loss_rate",
            ],
            lambda: round(
                v["cane_rate"]
                + v["imbibition"]
                - sum(
                    v[k]
                    for k in (
                        "bagasse_rate",
                        "sugar_rate",
                        "mud_rate",
                        "molasses_rate",
                        "evaporation_rate",
                        "loss_rate",
                    )
                ),
                3,
            ),
        ),
        "steam_duty_mw": calc(["steam_rate"], lambda: round(v["steam_rate"] * 2200 / 3600, 3)),
        "fuel_input_mw": calc(
            ["fuel_rate", "fuel_lhv"], lambda: round(v["fuel_rate"] * v["fuel_lhv"] / 3600, 3)
        ),
        "boiler_useful_mw": calc(
            ["boiler_steam", "steam_enthalpy", "feedwater_enthalpy"],
            lambda: round(
                v["boiler_steam"] * (v["steam_enthalpy"] - v["feedwater_enthalpy"]) / 3600, 3
            ),
        ),
        "boiler_loss_mw": calc(
            ["fuel_rate", "fuel_lhv", "boiler_steam", "steam_enthalpy", "feedwater_enthalpy"],
            lambda: round(
                (
                    v["fuel_rate"] * v["fuel_lhv"]
                    - v["boiler_steam"] * (v["steam_enthalpy"] - v["feedwater_enthalpy"])
                )
                / 3600,
                3,
            ),
        ),
    }


def simulated(at):
    hour = int(at.timestamp() // 3600)
    load = 1 + 0.045 * math.sin(hour / 19)
    v = {
        k: round(m["nominal"] * (1 + 0.018 * math.sin(hour / 7 + i)), 3)
        for i, (k, m) in enumerate(CATALOG.items())
    }
    for key in (
        "cane_rate",
        "sugar_rate",
        "bagasse_rate",
        "imbibition",
        "mud_rate",
        "molasses_rate",
        "loss_rate",
    ):
        v[key] = round(CATALOG[key]["nominal"] * load, 3)
    v["juice_rate"] = round(v["cane_rate"] + v["imbibition"] - v["bagasse_rate"], 3)
    v["clear_juice_rate"] = round(v["juice_rate"] - v["mud_rate"], 3)
    v["syrup_rate"] = round(v["sugar_rate"] + v["molasses_rate"] + v["loss_rate"], 3)
    v["evaporation_rate"] = round(
        v["juice_rate"]
        - sum(v[k] for k in ("sugar_rate", "mud_rate", "molasses_rate", "loss_rate")),
        3,
    )
    if hour % 24 in (8, 9, 10):
        v["steam_rate"] = 126
        v["syrup_brix"] = 60.5
    return v


@router.get("/view")
def view(
    mode: Literal["recorded", "simulation", "test"] = "recorded",
    days: int = Query(30, ge=1, le=30),
    context: MillContext = Depends(get_context),
    db: Session = Depends(get_db),
):
    now = datetime.now(UTC)
    end = now.replace(minute=0, second=0, microsecond=0)
    targets = {
        t.metric_key: t
        for t in db.scalars(
            select(ProcessTarget).where(
                ProcessTarget.tenant_id == context.tenant_id, ProcessTarget.mode == mode
            )
        )
    }
    metrics = [
        {
            **m,
            "low": targets[k].low if k in targets else m["low"],
            "high": targets[k].high if k in targets else m["high"],
        }
        for k, m in CATALOG.items()
    ]
    history = []
    rejected = 0
    statuses = {}
    truncated = False
    if mode == "simulation":
        history = [
            {"at": (at := end - timedelta(hours=h)).isoformat(), "values": simulated(at)}
            for h in reversed(range(days * 24))
        ]
    else:
        rows = db.scalars(
            select(ProductionRecord)
            .where(
                ProductionRecord.tenant_id == context.tenant_id,
                ProductionRecord.metric_key.in_(CATALOG),
                ProductionRecord.event_at >= now - timedelta(days=days),
                ProductionRecord.event_at <= now,
                ProductionRecord.voided_at.is_(None),
                ProductionRecord.source != "simulation",
                ProductionRecord.source != "gateway_test",
            )
            .order_by(ProductionRecord.event_at.desc(), ProductionRecord.received_at.desc())
            .limit(10001)
        ).all()
        if mode == "test":
            rows = []
        truncated = len(rows) > 10000
        rows = list(reversed(rows[:10000]))
        samples = {}
        for row in rows:
            if row.unit != CATALOG[row.metric_key]["unit"] or row.value < 0:
                rejected += 1
                continue
            at = row.event_at.replace(tzinfo=UTC) if row.event_at.tzinfo is None else row.event_at
            samples.setdefault(at.isoformat(), {})[row.metric_key] = float(row.value)
            statuses[row.metric_key] = {
                "at": at.isoformat(),
                "quality": "good",
                "source": "manual",
                "stale": now - at > timedelta(hours=2),
                "value": float(row.value),
            }
        telemetry = db.scalars(
            select(TelemetrySample)
            .where(
                TelemetrySample.tenant_id == context.tenant_id,
                TelemetrySample.mode == mode,
                TelemetrySample.event_at >= now - timedelta(days=days),
                TelemetrySample.event_at <= now,
            )
            .order_by(TelemetrySample.event_at.desc(), TelemetrySample.received_at.desc())
            .limit(10001)
        ).all()
        truncated = truncated or len(telemetry) > 10000
        for row in reversed(telemetry[:10000]):
            at = row.event_at.replace(tzinfo=UTC) if row.event_at.tzinfo is None else row.event_at
            value = float(row.value) if row.quality == "good" and row.value is not None else None
            samples.setdefault(at.isoformat(), {})[row.metric_key] = value
            if row.metric_key not in statuses or at.isoformat() >= statuses[row.metric_key]["at"]:
                statuses[row.metric_key] = {
                    "at": at.isoformat(),
                    "quality": row.quality,
                    "source": row.source,
                    "source_at": row.source_at,
                    "value": value,
                    "stale": now - at > timedelta(seconds=60 if row.source == "gateway" else 7200),
                }
        history = [{"at": at, "values": values} for at, values in sorted(samples.items())]
    latest = history[-1] if history else {"at": None, "values": {}}
    # Engineering balances require a coherent timestamp and valid, fresh inputs.
    balance_values = latest["values"].copy()
    if mode != "simulation":
        balance_values = {
            key: value
            for key, value in balance_values.items()
            if (status := statuses.get(key))
            and status["quality"] == "good"
            and not status["stale"]
            and status["at"] == latest["at"]
        }
    if mode != "simulation" and statuses:
        latest = {"at": latest["at"], "values": {k: s["value"] for k, s in statuses.items()}}
    stale = any(s["stale"] for s in statuses.values())
    alerts = [
        {
            "key": m["key"],
            "stage": m["stage"],
            "label": m["label"],
            "value": latest["values"][m["key"]],
            "low": m["low"],
            "high": m["high"],
            "unit": m["unit"],
        }
        for m in metrics
        if latest["values"].get(m["key"]) is not None
        and not statuses.get(m["key"], {}).get("stale", False)
        and not m["low"] <= latest["values"][m["key"]] <= m["high"]
    ]
    return {
        "mode": mode,
        "metrics": metrics,
        "history": history,
        "latest": latest,
        "stale": stale,
        "rejected": rejected,
        "alerts": alerts,
        "balances": balances(balance_values),
        "statuses": statuses,
        "truncated": truncated,
    }


class TargetInput(BaseModel):
    mode: Literal["recorded", "simulation"]
    metric_key: str
    low: float = Field(ge=0, le=100000, allow_inf_nan=False)
    high: float = Field(ge=0, le=100000, allow_inf_nan=False)

    @model_validator(mode="after")
    def ordered(self):
        if self.low >= self.high:
            raise ValueError("Lower target must be less than upper target")
        return self


@router.post("/targets")
def save_target(
    payload: TargetInput,
    context: MillContext = Depends(require_roles(*OWNER_MANAGER)),
    db: Session = Depends(get_db),
):
    if payload.metric_key not in CATALOG:
        raise HTTPException(422, "Unknown process metric")
    # Serialize first-time target creation as well as updates within each mill.
    db.scalar(select(Tenant).where(Tenant.id == context.tenant_id).with_for_update())
    target = db.scalar(
        select(ProcessTarget)
        .where(
            ProcessTarget.tenant_id == context.tenant_id,
            ProcessTarget.mode == payload.mode,
            ProcessTarget.metric_key == payload.metric_key,
        )
        .with_for_update()
    )
    if target is None:
        target = ProcessTarget(tenant_id=context.tenant_id, **payload.model_dump())
        db.add(target)
    else:
        target.low, target.high = payload.low, payload.high
    db.flush()
    db.add(
        AuditLog(
            tenant_id=context.tenant_id,
            actor_id=context.user.id,
            action="process.target_updated",
            entity_type="process_target",
            entity_id=target.id,
        )
    )
    db.commit()
    return {"saved": True}
