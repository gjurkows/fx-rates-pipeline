import logging
from datetime import date
from typing import Final

import pytest

from fx_rates_pipeline.core.dates import raw_key
from fx_rates_pipeline.core.use_cases import fetch_day
from tests.fakes import (
    FailingRatesSource,
    FakeRatesSource,
    InMemoryRawStore,
)

DAY: Final = date(2026, 12, 1)
TEXT: Final = "table A as NBP sent it"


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
