from datetime import date, datetime
from typing import Final
from zoneinfo import ZoneInfo

WARSAW_TZ: Final = ZoneInfo("Europe/Warsaw")


def warsaw_today(now: datetime) -> date:
    """The date in Warsaw at the moment now (which must have a time zone)."""

    if now.tzinfo is None:
        # Without a time zone, astimezone() would quietly assume the machine's
        # local one, so the same call gives different dates on a laptop and on
        # Lambda (UTC). Fail loudly instead.
        raise ValueError(
            f"now must have a time zone, got naive datetime {now.isoformat()}; "
            "use e.g. datetime.now(UTC)"
        )

    return now.astimezone(WARSAW_TZ).date()


def raw_key(day: date) -> str:
    """The raw file's key for one day, e.g. nbp/table-a/2026/12/2026-12-01.json."""

    return f"nbp/table-a/{day.year}/{day.month:02}/{day.isoformat()}.json"
