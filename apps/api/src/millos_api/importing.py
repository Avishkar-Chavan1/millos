"""Bounded spreadsheet parsing. Formulas are never evaluated or imported."""

import base64
import csv
import hashlib
import io
import zipfile
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from openpyxl import load_workbook
from pydantic import BaseModel, Field

from millos_api.routes.process import CATALOG


class Upload(BaseModel):
    filename: str = Field(min_length=1, max_length=200)
    content: str = Field(max_length=2_800_000)


class Column(BaseModel):
    column: str
    metric_key: str
    unit: str


class ImportInput(Upload):
    timestamp_column: str
    utc_offset_minutes: int = Field(default=330, ge=-720, le=840)
    # Empty columns means long format: one measurement per row.
    columns: list[Column] = Field(default_factory=list, max_length=27)
    metric_column: str = "metric_key"
    value_column: str = "value"
    unit_column: str = "unit"


def read_table(payload: Upload):
    try:
        raw = base64.b64decode(payload.content, validate=True)
        if len(raw) > 2_000_000:
            raise ValueError("File exceeds 2 MB")
        if payload.filename.lower().endswith(".csv"):
            table = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        elif payload.filename.lower().endswith(".xlsx"):
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                if sum(i.file_size for i in archive.infolist()) > 20_000_000:
                    raise ValueError("Expanded workbook exceeds 20 MB")
            book = load_workbook(io.BytesIO(raw), read_only=True, data_only=False, keep_links=False)
            try:
                sheet = book.worksheets[0]
                table = []
                for row in sheet.iter_rows(values_only=True):
                    table.append(list(row))
                    if len(table) > 5001 or len(row) > 100:
                        raise ValueError("Maximum 5,000 rows and 100 columns")
            finally:
                book.close()
        else:
            raise ValueError("Use UTF-8 CSV or .xlsx (first worksheet); .xls is not supported")
        if not table or len(table) > 5001 or max(map(len, table)) > 100:
            raise ValueError("Expected a header and at most 5,000 rows / 100 columns")
        headers = [str(v).strip() if v is not None else "" for v in table[0]]
        if not all(headers) or len(set(headers)) != len(headers):
            raise ValueError("Column headers must be nonempty and unique")
        rows = []
        for row in table[1:]:
            if len(row) > len(headers):
                raise ValueError("A row has more cells than the header")
            rows.append(dict(zip(headers, row + [None] * (len(headers) - len(row)), strict=True)))
        return hashlib.sha256(raw).hexdigest(), headers, rows
    except (ValueError, UnicodeError, zipfile.BadZipFile, KeyError, OSError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(422, "Cannot read workbook; export a valid CSV or XLSX") from exc


class TimestampError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


METRIC_ALIASES = {
    "sugar_production": "sugar_rate",
    "pol_extraction": "extraction",
    "process_steam": "steam_rate",
    "unaccounted_mass": "loss_rate",
}


def timestamp(value, offset, now=None):
    try:
        at = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).strip())
        if at.tzinfo is None:
            at = (at - timedelta(minutes=offset)).replace(tzinfo=UTC)
        at = at.astimezone(UTC)
    except (ValueError, TypeError, OverflowError):
        raise TimestampError(
            "invalid_timestamp", "Date could not be read. Use YYYY-MM-DDTHH:MM:SS with a timezone."
        ) from None
    if at.year < 2000:
        raise TimestampError("old_timestamp", "Date must be in the year 2000 or later.")
    if at > (now or datetime.now(UTC)) + timedelta(minutes=5):
        raise TimestampError(
            "future_timestamp",
            "Reading is more than 5 minutes ahead of the server clock. "
            "Check the date and timezone.",
        )
    return at.isoformat()


def normalized(key, value, unit):
    if key not in CATALOG:
        raise ValueError(f"Unknown metric: {key}")
    expected = CATALOG[key]["unit"]
    factors = {
        ("kg/h", "t/h"): Decimal("0.001"),
        ("kW", "MW"): Decimal("0.001"),
        ("kPa", "bar"): Decimal("0.01"),
    }
    if unit != expected and (unit, expected) not in factors:
        raise ValueError(f"{key}: expected {expected}; unsupported unit {unit}")
    try:
        number = Decimal(str(value).strip()) * factors.get((unit, expected), Decimal(1))
        if not number.is_finite() or number < 0 or number > Decimal("1000000000"):
            raise ValueError()
        if expected in ("%", "°Bx") and number > 100 or expected == "pH" and number > 14:
            raise ValueError()
        return float(number.quantize(Decimal("0.000001"))), expected
    except (InvalidOperation, ValueError):
        raise ValueError(
            f"{key}: value is missing, nonnumeric, or outside physical bounds"
        ) from None


def preview(payload: ImportInput, now=None):
    now = now or datetime.now(UTC)
    checksum, headers, raw_rows = read_table(payload)
    required = [payload.timestamp_column] + (
        [c.column for c in payload.columns]
        if payload.columns
        else [payload.metric_column, payload.value_column, payload.unit_column]
    )
    if any(h not in headers for h in required):
        raise HTTPException(422, "Select existing columns for every mapping")
    rows, errors, seen = [], [], set()
    for index, raw in enumerate(raw_rows, 2):
        if all(v in (None, "") for v in raw.values()):
            continue
        try:
            at = timestamp(raw[payload.timestamp_column], payload.utc_offset_minutes, now)
            measurements = [(c.metric_key, raw[c.column], c.unit) for c in payload.columns]
            if not measurements:
                measurements = [
                    (
                        str(raw[payload.metric_column]).strip(),
                        raw[payload.value_column],
                        str(raw[payload.unit_column]).strip(),
                    )
                ]
            for key, value, unit in measurements:
                key = METRIC_ALIASES.get(key, key)
                number, unit = normalized(key, value, unit)
                if (key, at) in seen:
                    raise ValueError(f"Duplicate metric/timestamp within file: {key}")
                seen.add((key, at))
                rows.append(
                    dict(metric_key=key, value=number, unit=unit, event_at=at, quality="good")
                )
        except TimestampError as exc:
            errors.append(
                {
                    "row": index,
                    "column": payload.timestamp_column,
                    "value": str(raw[payload.timestamp_column]),
                    "code": exc.code,
                    "message": str(exc),
                }
            )
        except ValueError as exc:
            errors.append({"row": index, "message": str(exc)})
        if len(rows) > 10000:
            raise HTTPException(422, "Maximum 10,000 measurements per import")
    if not rows and not errors:
        errors.append({"row": 0, "message": "File contains no measurements"})
    return checksum, rows, errors
