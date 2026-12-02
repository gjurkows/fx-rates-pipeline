from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final

import pytest

from fx_rates_pipeline.entrypoints.cli import run
from tests.fakes import FailingRatesSource, FakeRatesSource

# Midday, so the date is the same in UTC and in Warsaw. Tests that care about
# the time zone pick their own time.
NOW: Final = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
TEXT: Final = "table A as NBP sent it"


def env_with_raw_dir(raw_dir: Path) -> dict[str, str]:
    """Environment variables for run(): files go to raw_dir (values are strings)."""
    return {"RAW_DIR": str(raw_dir)}


def test_fetch_saves_raw_file_under_raw_dir(tmp_path: Path) -> None:
    source = FakeRatesSource(TEXT)

    run(["fetch", "--date", "2026-12-01"], env_with_raw_dir(tmp_path), source, NOW)

    # The key is spelled out: this checks the whole path, end to end.
    saved = tmp_path / "nbp" / "table-a" / "2026" / "12" / "2026-12-01.json"
    assert saved.read_text(encoding="utf-8") == TEXT


def test_fetch_prints_saved_key_and_returns_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = FakeRatesSource(TEXT)

    exit_code = run(
        ["fetch", "--date", "2026-12-01"], env_with_raw_dir(tmp_path), source, NOW
    )

    assert exit_code == 0
    assert capsys.readouterr().out == "saved nbp/table-a/2026/12/2026-12-01.json\n"


def test_fetch_asks_for_the_given_date(tmp_path: Path) -> None:
    source = FakeRatesSource(TEXT)

    # Not NOW's date: a different one shows --date wins over the clock.
    run(["fetch", "--date", "2026-11-13"], env_with_raw_dir(tmp_path), source, NOW)

    assert source.asked_days == [date(2026, 11, 13)]


def test_fetch_defaults_to_today_in_warsaw(tmp_path: Path) -> None:
    source = FakeRatesSource(TEXT)
    # 23:30 UTC on 1 December is already 00:30 on 2 December in Warsaw, so
    # using the UTC date by mistake would ask for the wrong day.
    now = datetime(2026, 12, 1, 23, 30, tzinfo=UTC)

    run(["fetch"], env_with_raw_dir(tmp_path), source, now)

    assert source.asked_days == [date(2026, 12, 2)]


def test_fetch_prints_no_data_and_returns_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = FakeRatesSource(None)

    exit_code = run(
        ["fetch", "--date", "2026-11-29"], env_with_raw_dir(tmp_path), source, NOW
    )

    assert exit_code == 0
    assert capsys.readouterr().out == "no data for 2026-11-29\n"


def test_fetch_saves_nothing_when_no_data(tmp_path: Path) -> None:
    source = FakeRatesSource(None)

    run(["fetch", "--date", "2026-11-29"], env_with_raw_dir(tmp_path), source, NOW)

    assert list(tmp_path.iterdir()) == []


def test_fetch_lets_source_errors_through(tmp_path: Path) -> None:
    source = FailingRatesSource()

    with pytest.raises(RuntimeError, match="NBP is down"):
        run(["fetch", "--date", "2026-12-01"], env_with_raw_dir(tmp_path), source, NOW)


def test_fetch_rejects_invalid_date(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = FakeRatesSource(TEXT)

    with pytest.raises(SystemExit) as exc_info:
        run(["fetch", "--date", "2026-13-01"], env_with_raw_dir(tmp_path), source, NOW)

    assert exc_info.value.code == 2
    assert "invalid fromisoformat value: '2026-13-01'" in capsys.readouterr().err
    assert source.asked_days == []


def test_fetch_rejects_future_date(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # NBP answers a future date with 400 "Invalid date range", so the CLI
    # stops it first: a typo shouldn't become a call to NBP and a traceback.
    source = FakeRatesSource(TEXT)

    with pytest.raises(SystemExit) as exc_info:
        run(["fetch", "--date", "2026-12-02"], env_with_raw_dir(tmp_path), source, NOW)

    assert exc_info.value.code == 2
    assert "in the future" in capsys.readouterr().err
    assert source.asked_days == []


def test_fetch_accepts_today_in_warsaw(tmp_path: Path) -> None:
    source = FakeRatesSource(TEXT)
    # In UTC it's still 1 December, but in Warsaw it's already 2 December, so
    # --date 2026-12-02 is today, not the future. Comparing with the UTC date
    # by mistake would reject it.
    now = datetime(2026, 12, 1, 23, 30, tzinfo=UTC)

    run(["fetch", "--date", "2026-12-02"], env_with_raw_dir(tmp_path), source, now)

    assert source.asked_days == [date(2026, 12, 2)]


def test_cli_requires_a_command(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    source = FakeRatesSource(TEXT)

    with pytest.raises(SystemExit) as exc_info:
        run([], env_with_raw_dir(tmp_path), source, NOW)

    assert exc_info.value.code == 2
    assert "the following arguments are required: command" in capsys.readouterr().err
    assert source.asked_days == []
