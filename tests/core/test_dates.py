from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from fx_rates_pipeline.core.dates import raw_key, warsaw_today


def test_warsaw_today_winter_evening_utc_is_still_same_day() -> None:
    now = datetime(2026, 12, 1, 22, 59, 59, tzinfo=UTC)

    assert warsaw_today(now) == date(2026, 12, 1)


def test_warsaw_today_winter_late_utc_is_next_day_in_warsaw() -> None:
    now = datetime(2026, 12, 1, 23, 00, 00, tzinfo=UTC)

    assert warsaw_today(now) == date(2026, 12, 2)


def test_warsaw_today_summer_uses_two_hour_offset() -> None:
    now = datetime(2026, 7, 1, 22, 00, 00, tzinfo=UTC)

    assert warsaw_today(now) == date(2026, 7, 2)


def test_warsaw_today_midday_is_same_date() -> None:
    now = datetime(2026, 7, 1, 12, 00, 00, tzinfo=ZoneInfo("Europe/Warsaw"))

    assert warsaw_today(now) == date(2026, 7, 1)


def test_warsaw_today_accepts_other_time_zones() -> None:
    now = datetime(2026, 12, 1, 18, 00, 00, tzinfo=ZoneInfo("America/New_York"))

    assert warsaw_today(now) == date(2026, 12, 2)


def test_warsaw_today_rejects_naive_datetime() -> None:
    now = datetime(2026, 12, 1, tzinfo=None)  # noqa: DTZ001  naive on purpose: this test checks it's refused

    with pytest.raises(ValueError, match="must have a time zone") as exc_info:
        warsaw_today(now)

    assert "2026-12-01T00:00:00" in str(exc_info.value)


def test_raw_key_for_a_day() -> None:
    day = date(2026, 12, 1)

    assert raw_key(day) == "nbp/table-a/2026/12/2026-12-01.json"


def test_raw_key_pads_month_and_day() -> None:
    day = date(2026, 1, 5)

    assert raw_key(day) == "nbp/table-a/2026/01/2026-01-05.json"


def test_raw_keys_sort_like_dates() -> None:
    dates = [
        date(2026, 2, 15),
        date(2026, 10, 1),
        date(2026, 6, 5),
        date(2026, 6, 10),
        date(2025, 12, 31),
    ]

    sorted_raw_keys = sorted([raw_key(d) for d in dates])
    raw_keys_from_sorted_dates = [raw_key(d) for d in sorted(dates)]

    assert sorted_raw_keys == raw_keys_from_sorted_dates


def test_raw_keys_of_a_month_share_a_prefix() -> None:
    dec_1 = date(2026, 12, 1)
    dec_31 = date(2026, 12, 31)
    jan_1 = date(2027, 1, 1)

    assert raw_key(dec_1).startswith("nbp/table-a/2026/12/")
    assert raw_key(dec_31).startswith("nbp/table-a/2026/12/")

    assert raw_key(jan_1).startswith("nbp/table-a/2027/01/")
