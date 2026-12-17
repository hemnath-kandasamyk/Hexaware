"""Input validation shared by the console menu and the service layer."""

from __future__ import annotations

import re
from datetime import date, datetime

_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d")


def require_text(value: str | None, field: str, max_length: int = 200) -> str:
    """Return stripped text or raise ``ValueError`` when empty/too long."""
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValueError(f"{field} is required and cannot be empty.")
    if len(text) > max_length:
        raise ValueError(f"{field} must be at most {max_length} characters.")
    return text


def require_optional_text(value: str | None, field: str, max_length: int = 500) -> str:
    text = "" if value is None else str(value).strip()
    if len(text) > max_length:
        raise ValueError(f"{field} must be at most {max_length} characters.")
    return text


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def validate_email(email: str, field: str = "Email") -> str:
    value = normalize_email(email)
    if not value:
        raise ValueError(f"{field} is required and cannot be empty.")
    if len(value) > 200:
        raise ValueError(f"{field} must be at most 200 characters.")
    if not _EMAIL_PATTERN.match(value):
        raise ValueError(f"{field} '{email}' is not a valid e-mail address.")
    return value


def parse_int(value: int | str | None, field: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a whole number.")
    if isinstance(value, int):
        return value
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValueError(f"{field} is required.")
    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"{field} must be a whole number, got '{text}'.") from exc


def parse_positive_int(value: int | str | None, field: str) -> int:
    number = parse_int(value, field)
    if number <= 0:
        raise ValueError(f"{field} must be greater than zero.")
    return number


def parse_date(
    value: date | datetime | str | None,
    field: str,
    default: date | None = None,
    allow_empty: bool = False,
) -> date | None:
    """Parse an ISO (``YYYY-MM-DD``) or day-first date string."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = "" if value is None else str(value).strip()
    if not text:
        if default is not None:
            return default
        if allow_empty:
            return None
        raise ValueError(f"{field} is required (use YYYY-MM-DD).")
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"{field} '{text}' is not a valid date. Use YYYY-MM-DD.")


def validate_date_order(
    start: date | None,
    end: date | None,
    start_field: str = "Start date",
    end_field: str = "End date",
) -> None:
    if start is not None and end is not None and end < start:
        raise ValueError(f"{end_field} cannot be before {start_field}.")


def validate_choice(value: str | None, allowed: tuple[str, ...] | list[str], field: str) -> str:
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValueError(f"{field} is required. Allowed values: {', '.join(allowed)}.")
    for option in allowed:
        if text.lower() == option.lower():
            return option
    raise ValueError(
        f"{field} '{text}' is not valid. Allowed values: {', '.join(allowed)}."
    )


def mask_name(name: str) -> str:
    """Mask all but the first letter of each word (optional privacy feature)."""
    if not name:
        return ""
    parts = []
    for word in str(name).split():
        parts.append(word[0] + "*" * max(len(word) - 1, 2))
    return " ".join(parts)


def mask_email(email: str) -> str:
    if not email or "@" not in email:
        return "****"
    local, domain = email.split("@", 1)
    visible = local[:1]
    return f"{visible}{'*' * max(len(local) - 1, 2)}@{domain}"


def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) <= 4:
        return "****" if digits else ""
    return "*" * (len(digits) - 4) + digits[-4:]
