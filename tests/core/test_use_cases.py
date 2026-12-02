import logging
from datetime import date
from typing import Final

import pytest

from fx_rates_pipeline.core.dates import raw_key
from fx_rates_pipeline.core.use_cases import fetch_day

DAY: Final = date(2026, 12, 1)
TEXT: Final = "table A as NBP sent it"


class FakeRatesSource:
    """Returns the text it was given (None: no data) and records the days asked."""

    def __init__(self, text: str | None) -> None:
        self.asked_days: list[date] = []
        self.text = text

    def fetch_table_a(self, day: date) -> str | None:
        self.asked_days.append(day)
        return self.text


class FailingRatesSource:
    """Raises like NbpClient does on a server error or a timeout."""

    def fetch_table_a(self, day: date) -> str | None:
        raise RuntimeError("NBP is down")


class InMemoryRawStore:
    """A RawStore in a dict, so tests can see exactly what was saved."""

    def __init__(self) -> None:
        self.saved: dict[str, str] = {}

    def save(self, key: str, text: str) -> None:
        self.saved[key] = text

    def load(self, key: str) -> str:
        return self.saved[key]


def test_fetch_day_saves_text_under_raw_key() -> None:
    source = FakeRatesSource(TEXT)
    store = InMemoryRawStore()

    fetch_day(DAY, source, store)

    assert store.saved == {raw_key(DAY): TEXT}


def test_fetch_day_returns_saved_key() -> None:
    source = FakeRatesSource(TEXT)
    store = InMemoryRawStore()

    key = fetch_day(DAY, source, store)

    assert key == raw_key(DAY)


def test_fetch_day_asks_source_for_the_given_day() -> None:
    day = date(2026, 11, 13)
    source = FakeRatesSource(TEXT)
    store = InMemoryRawStore()

    fetch_day(day, source, store)

    assert source.asked_days == [day]


def test_fetch_day_returns_none_when_no_data() -> None:
    source = FakeRatesSource(None)
    store = InMemoryRawStore()

    key = fetch_day(DAY, source, store)

    assert key is None


def test_fetch_day_saves_nothing_when_no_data() -> None:
    source = FakeRatesSource(None)
    store = InMemoryRawStore()

    fetch_day(DAY, source, store)

    assert store.saved == {}


def test_fetch_day_logs_no_data(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    source = FakeRatesSource(None)
    store = InMemoryRawStore()

    fetch_day(DAY, source, store)

    assert caplog.record_tuples == [
        ("fx_rates_pipeline.core.use_cases", logging.INFO, "no data for 2026-12-01")
    ]


def test_fetch_day_lets_source_errors_through() -> None:
    source = FailingRatesSource()
    store = InMemoryRawStore()

    with pytest.raises(RuntimeError, match="NBP is down"):
        fetch_day(DAY, source, store)


def test_fetch_day_saves_nothing_when_source_raises() -> None:
    source = FailingRatesSource()
    store = InMemoryRawStore()

    with pytest.raises(RuntimeError):
        fetch_day(DAY, source, store)

    assert store.saved == {}


def test_fetch_day_twice_keeps_one_copy_with_new_text() -> None:
    source = FakeRatesSource("first run")
    store = InMemoryRawStore()

    fetch_day(DAY, source, store)
    source.text = "second run"
    fetch_day(DAY, source, store)

    assert store.saved == {raw_key(DAY): "second run"}
