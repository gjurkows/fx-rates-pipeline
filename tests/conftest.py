"""Fixtures shared by all tests: pytest finds them here without any import."""

from pathlib import Path

import pytest

NBP_FIXTURES = Path(__file__).parent / "fixtures" / "nbp"


@pytest.fixture
def table_a_day() -> str:
    """Table A for one working day, 2026-12-01, exactly as NBP sent it."""
    return (NBP_FIXTURES / "table_a_2026-12-01.json").read_text(encoding="utf-8")


@pytest.fixture
def table_a_range() -> str:
    """Table A for 2026-11-09 to 2026-11-15: a weekend and a holiday, so 4 tables."""
    return (NBP_FIXTURES / "table_a_2026-11-09_2026-11-15.json").read_text(
        encoding="utf-8"
    )


@pytest.fixture
def table_a_no_data() -> str:
    """The body of NBP's 404 for a day without a table (plain text, not JSON)."""
    return (NBP_FIXTURES / "table_a_2026-11-14_no_data.txt").read_text(encoding="utf-8")
