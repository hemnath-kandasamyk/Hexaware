"""Console presentation helpers (tables, headings, coloured-free messages)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterable, Sequence


def print_section(title: str) -> None:
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


def print_success(message: str) -> None:
    print(f"[OK] {message}")


def print_error(message: str) -> None:
    print(f"[ERROR] {message}")


def print_warning(message: str) -> None:
    print(f"[WARN] {message}")


def print_info(message: str) -> None:
    print(f"[INFO] {message}")


def _cell_text(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def print_table(
    headers: Sequence[str],
    rows: Iterable[Sequence[Any]],
    max_width: int = 42,
    empty_message: str = "No rows to display.",
) -> None:
    """Print an ASCII table, truncating cells that are too wide."""
    prepared = [[_cell_text(value) for value in row] for row in rows]
    if not prepared:
        print(empty_message)
        return

    widths = []
    for index, header in enumerate(headers):
        longest = len(str(header))
        for row in prepared:
            if index < len(row):
                longest = max(longest, min(len(row[index]), max_width))
        widths.append(max(longest, 4))

    def render(row: Sequence[str]) -> str:
        cells = []
        for index, width in enumerate(widths):
            text = row[index] if index < len(row) else ""
            if len(text) > width:
                text = text[: max(width - 3, 1)] + "..."
            cells.append(text.ljust(width))
        return "| " + " | ".join(cells) + " |"

    separator = "+-" + "-+-".join("-" * width for width in widths) + "-+"
    print(separator)
    print(render([str(header) for header in headers]))
    print(separator)
    for row in prepared:
        print(render(row))
    print(separator)
