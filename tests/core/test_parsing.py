import json
from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from fx_rates_pipeline.core.models import Rate
from fx_rates_pipeline.core.parsing import ParseError, parse_table_a

# One table with one rate, in NBP's format. The tests below change one thing in it.
ONE_RATE = (
    '[{"table":"A","no":"218/A/NBP/2026","effectiveDate":"2026-11-09",'
    '"rates":[{"currency":"bat (Tajlandia)","code":"THB","mid":2.7060}]}]'
)


def error_locations(
    exc_info: pytest.ExceptionInfo[ParseError],
) -> set[tuple[int | str, ...]]:
    """Where each validation error happened, e.g. (0, "rates", 0, "mid").

    ParseError keeps Pydantic's ValidationError as its __cause__, so the
    tests can still check exactly what failed.
    """
    cause = exc_info.value.__cause__
    assert isinstance(cause, ValidationError)
    return {tuple(error["loc"]) for error in cause.errors()}


# Normal cases


def test_parse_single_day_returns_all_rates(table_a_day: str) -> None:
    rates = parse_table_a(table_a_day)

    assert len(rates) == 32


def test_parse_single_day_builds_correct_rate(table_a_day: str) -> None:
    rates = parse_table_a(table_a_day)
    usd_rate = next(rate for rate in rates if rate.currency_code == "USD")

    assert usd_rate == Rate(
        effective_date=date(2026, 12, 1),
        currency_code="USD",
        rate=Decimal("4.0779"),
        table_no="233/A/NBP/2026",
    )


def test_parse_single_day_sets_same_date_and_table_on_every_rate(
    table_a_day: str,
) -> None:
    rates = parse_table_a(table_a_day)

    assert {(rate.effective_date, rate.table_no) for rate in rates} == {
        (date(2026, 12, 1), "233/A/NBP/2026")
    }


def test_parse_single_day_returns_each_currency_once(table_a_day: str) -> None:
    rates = parse_table_a(table_a_day)
    codes = [rate.currency_code for rate in rates]

    assert len(codes) == len(set(codes))


# Ranges


def test_parse_range_returns_rates_for_working_days_only(table_a_range: str) -> None:
    rates = parse_table_a(table_a_range)

    assert {rate.effective_date for rate in rates} == {
        date(2026, 11, 9),
        date(2026, 11, 10),
        date(2026, 11, 12),
        date(2026, 11, 13),
    }


def test_parse_range_keeps_table_number_per_day(table_a_range: str) -> None:
    rates = parse_table_a(table_a_range)

    assert {(rate.effective_date, rate.table_no) for rate in rates} == {
        (date(2026, 11, 9), "218/A/NBP/2026"),
        (date(2026, 11, 10), "219/A/NBP/2026"),
        (date(2026, 11, 12), "220/A/NBP/2026"),
        (date(2026, 11, 13), "221/A/NBP/2026"),
    }


def test_parse_range_returns_all_rates_of_every_table(table_a_range: str) -> None:
    rates = parse_table_a(table_a_range)
    expected = sum(len(table["rates"]) for table in json.loads(table_a_range))

    assert len(rates) == expected


# Decimal digits


def test_parse_keeps_trailing_zeros() -> None:
    rates = parse_table_a(ONE_RATE)

    assert str(rates[0].rate) == "2.7060"


def test_parse_returns_decimal_not_float() -> None:
    rates = parse_table_a(ONE_RATE)

    assert isinstance(rates[0].rate, Decimal)


def test_parse_keeps_trailing_zeros_in_real_data(table_a_range: str) -> None:
    rates = parse_table_a(table_a_range)

    assert "2.7060" in {str(rate.rate) for rate in rates}


# Bad input


def test_parse_rejects_negative_rate() -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_table_a(ONE_RATE.replace('"mid":2.7060', '"mid":-2.7060'))

    # This check happens in Rate, not in NBP's shape, so the location is
    # Rate's field name, without the table and rate position.
    assert error_locations(exc_info) == {("rate",)}


def test_parse_rejects_invalid_currency_code() -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_table_a(ONE_RATE.replace('"code":"THB"', '"code":"THBx"'))

    assert error_locations(exc_info) == {("currency_code",)}


@pytest.mark.parametrize(
    ("removed", "location"),
    [
        ('"no":"218/A/NBP/2026",', (0, "no")),
        ('"effectiveDate":"2026-11-09",', (0, "effectiveDate")),
        ('"code":"THB",', (0, "rates", 0, "code")),
        (',"mid":2.7060', (0, "rates", 0, "mid")),
    ],
    ids=["no", "effectiveDate", "code", "mid"],
)
def test_parse_rejects_missing_field(
    removed: str, location: tuple[int | str, ...]
) -> None:
    raw = ONE_RATE.replace(removed, "")
    assert raw != ONE_RATE, "the test didn't remove anything"

    with pytest.raises(ParseError) as exc_info:
        parse_table_a(raw)

    # A missing field fails in NBP's shape (_NbpTable, _NbpRate), so the
    # location is a path: table index, NBP's field name, rate index, field.
    assert error_locations(exc_info) == {location}


def test_parse_rejects_invalid_json(table_a_no_data: str) -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_table_a(table_a_no_data)

    assert isinstance(exc_info.value.__cause__, json.JSONDecodeError)


# Error messages


def test_parse_error_message_for_invalid_json_shows_start_of_text(
    table_a_no_data: str,
) -> None:
    with pytest.raises(ParseError, match="not JSON") as exc_info:
        parse_table_a(table_a_no_data)

    assert "404 NotFound" in str(exc_info.value)


def test_parse_error_message_names_the_first_problem() -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_table_a(ONE_RATE.replace(',"mid":2.7060', ""))

    message = str(exc_info.value)
    assert "1 error(s)" in message
    assert "0.rates.0.mid" in message


def test_parse_error_message_stays_short_for_large_input(table_a_range: str) -> None:
    raw = table_a_range.replace('"table":"A"', '"table":"B"')

    with pytest.raises(ParseError) as exc_info:
        parse_table_a(raw)

    # Four tables, four errors, but one short line: no response text in it.
    message = str(exc_info.value)
    assert "4 error(s)" in message
    assert len(message) < 200


def test_parse_rejects_other_table_types() -> None:
    with pytest.raises(ParseError) as exc_info:
        parse_table_a(ONE_RATE.replace('"table":"A"', '"table":"B"'))

    assert error_locations(exc_info) == {(0, "table")}


# Edge cases


def test_parse_empty_list_returns_no_rates() -> None:
    assert parse_table_a("[]") == []


def test_parse_table_with_no_rates_returns_no_rates() -> None:
    raw = (
        '[{"table":"A","no":"218/A/NBP/2026","effectiveDate":"2026-11-09","rates":[]}]'
    )

    assert parse_table_a(raw) == []
