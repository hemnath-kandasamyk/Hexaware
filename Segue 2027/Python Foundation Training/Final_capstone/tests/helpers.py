"""Shared fixtures for the unit tests.

Tests run against the in-memory implementation with a frozen clock, so they are
deterministic and never touch the development SQL Server database.
"""

from __future__ import annotations

from datetime import date

from dao.in_memory_service_impl import InMemoryPrivacyServiceImpl

FIXED_TODAY = date(2026, 1, 15)


def build_service(today: date = FIXED_TODAY) -> InMemoryPrivacyServiceImpl:
    """Return an empty service with a frozen 'today'."""
    return InMemoryPrivacyServiceImpl(
        with_sample_data=False,
        today_provider=lambda: today,
    )


def add_master(service: InMemoryPrivacyServiceImpl, suffix: str = ""):
    """Create one principal, purpose, category and link; return them."""
    principal = service.add_principal(
        f"Test User{suffix}",
        f"test{suffix}@example.com",
        "+91-9000000000",
    )
    purpose = service.add_purpose(f"Marketing{suffix}", "Test purpose")
    category = service.add_category(f"Contact Details{suffix}", "Low")
    service.link_purpose_category(purpose.purpose_id, category.category_id)
    return principal, purpose, category
