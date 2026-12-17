"""Date helpers used by entities, services and reports."""

from __future__ import annotations

from datetime import date, datetime


def to_date(value: date | datetime | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    return value


def to_datetime(value: date | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.combine(value, datetime.min.time())


def format_date(value: date | datetime | None, fallback: str = "-") -> str:
    value = to_date(value)
    return value.isoformat() if value else fallback


def format_datetime(value: datetime | date | None, fallback: str = "-") -> str:
    value = to_datetime(value)
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else fallback
