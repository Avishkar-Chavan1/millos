"""Typed, reproducible import of public batch observations, never plant telemetry."""

import csv
import hashlib
import io
import math
from datetime import date, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data" / "biomass"
REVISION = "44a87599ece6208ac40ccf9809b3c3ee12add4fa"
SOURCE_URL = f"https://github.com/ORNL-RSEI/SMDemoBioref/blob/{REVISION}/Other/BiomassTracker.csv"
METRICS = [
    {
        "key": "bulk_density",
        "label": "Bulk density",
        "unit": "kg/m³",
        "source_column": "Average_Bulk_Density_from_Pile_ g/L",
        "conversion": "1 g/L = 1 kg/m³",
    },
    {
        "key": "dry_matter",
        "label": "Dry matter",
        "unit": "%",
        "source_column": "Average_DW_Raw_Biomass_from_Pile",
        "conversion": "Numeric fraction × 100; a range remains unavailable",
    },
    {
        "key": "dry_feed_rate",
        "label": "Dry biomass feed rate",
        "unit": "kg/h",
        "source_column": "Average_Metso_Flowrate_DW_lbs/hr",
        "conversion": "lb/h × 0.45359237",
    },
]


def parse_number(raw: str, maximum: float | None = None) -> float | None:
    try:
        value = float(raw)
    except (ValueError, TypeError):
        return None
    if not math.isfinite(value) or value < 0 or (maximum is not None and value > maximum):
        return None
    return value


def import_rows(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    required = {"Biomass_Number", "Date", "Biomass_Type", *(m["source_column"] for m in METRICS)}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError("Biomass CSV is missing required columns")
    rows = []
    for line, raw in enumerate(reader, start=2):
        serial = parse_number(raw["Date"])
        if serial is None or not serial.is_integer() or not 36526 <= serial <= 60000:
            raise ValueError(f"Invalid source date on CSV line {line}")
        source_date = (date(1899, 12, 30) + timedelta(days=int(serial))).isoformat()
        values, issues = {}, []
        for metric in METRICS:
            key = metric["key"]
            cell = raw[metric["source_column"]]
            value = parse_number(cell, 1 if key == "dry_matter" else None)
            if value is None:
                issue = (
                    "not reported" if cell.strip() in ("", "NA") else "not a single valid number"
                )
                issues.append(f"{metric['label']}: {issue}")
            factor = 100 if key == "dry_matter" else 0.45359237 if key == "dry_feed_rate" else 1
            values[key] = round(value * factor, 8) if value is not None else None
        rows.append(
            {
                "source_row": line,
                "batch_id": raw["Biomass_Number"],
                "source_date": source_date,
                "biomass_type": raw["Biomass_Type"],
                "values": values,
                "issues": issues,
                "raw": raw,
            }
        )
    return sorted(rows, key=lambda row: (row["source_date"], row["source_row"]))


def dataset():
    # Canonical UTF-8/LF hash is unchanged by Git's Windows CRLF checkout conversion.
    text = (DATA_DIR / "BiomassTracker.csv").read_text(encoding="utf-8")
    rows = import_rows(text)
    return {
        "id": "ornl-biomass-batches-v1",
        "title": "Stan Mayfield biomass batch records",
        "source_url": SOURCE_URL,
        "revision": REVISION,
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "license": "CC BY 4.0",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "citation": (
            "Welch, J.N., I. Nieves, E. Castro, V.R. Berrio, W. Vermerris, K.T. Shanmugam, "
            "L. Ingram and W.J. Sagues (2022). SMDemoBioref. "
            "https://doi.org/10.5281/zenodo.5682711"
        ),
        "description": (
            "Dated biomass batches received by a bagasse-to-ethanol demonstration biorefinery. "
            "These are irregular batch observations, not continuous sugar-mill sensor readings."
        ),
        "date_basis": (
            "Excel 1900 date system (1899-12-30 origin). Day precision only; source provides no "
            "measurement time or timezone. Date interpretation is an explicit import assumption."
        ),
        "limitations": (
            "Batch dates are receipt/log dates and may differ from measurement dates. "
            "Truckload ton units are unspecified and are not converted. Duplicate batch IDs are "
            "retained by source row. Missing values and ranges remain unavailable. No whole-mill "
            "balances are calculated. Data supplied without warranty; no source endorsement "
            "is implied."
        ),
        "modifications": (
            "Sorted by source date and CSV row; dates decoded, fractions converted to percent, "
            "g/L to kg/m³, lb/h to kg/h. Original cells retained."
        ),
        "metrics": METRICS,
        "total_rows": len(rows),
        "start_date": rows[0]["source_date"],
        "end_date": rows[-1]["source_date"],
        "coverage": {
            m["key"]: sum(r["values"][m["key"]] is not None for r in rows) for m in METRICS
        },
        "rows": rows,
    }
