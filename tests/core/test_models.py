from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from fx_rates_pipeline.core.models import Rate


@pytest.fixture
def valid_rate_data() -> dict[str, object]:
    # A new dict for every test, so a test can change it freely.
    return {
        "effective_date": "2026-12-01",
        "currency_code": "USD",
        "rate": "4.0779",
        "table_no": "233/A/NBP/2026",
    }


def assert_rejected(data: dict[str, object], field: str) -> None:
    """Check that validation fails, and fails because of `field`.

    Without the field check, a test passes for any error at all,
    for example a typo in another field's name.
    """
    with pytest.raises(ValidationError) as exc_info:
        Rate.model_validate(data)
    failed_fields = {error["loc"][0] for error in exc_info.value.errors()}
    assert failed_fields == {field}


def test_rate_accepts_valid_data(valid_rate_data: dict[str, object]) -> None:
    rate = Rate.model_validate(valid_rate_data)

    assert rate.effective_date == date(2026, 12, 1)
    assert rate.currency_code == "USD"
    assert rate.rate == Decimal("4.0779")
    assert rate.table_no == "233/A/NBP/2026"


def test_rate_keeps_all_decimal_places(valid_rate_data: dict[str, object]) -> None:
    valid_rate_data["rate"] = Decimal("2.7060")

    rate = Rate.model_validate(valid_rate_data)

    # Decimal("2.7060") == Decimal("2.706"), so only the string shows the lost zero.
    assert str(rate.rate) == "2.7060"


@pytest.mark.parametrize("value", ["usd", "USDX", "xUSD", "US", "U5D", ""])
def test_rate_rejects_invalid_currency_code(
    valid_rate_data: dict[str, object], value: str
) -> None:
    valid_rate_data["currency_code"] = value

    assert_rejected(valid_rate_data, "currency_code")


@pytest.mark.parametrize("value", ["0", "-1", "-0.0001"])
def test_rate_rejects_zero_or_negative_rate(
    valid_rate_data: dict[str, object], value: str
) -> None:
    valid_rate_data["rate"] = Decimal(value)

    assert_rejected(valid_rate_data, "rate")


def test_rate_accepts_smallest_positive_rate(
    valid_rate_data: dict[str, object],
) -> None:
    valid_rate_data["rate"] = Decimal("0.0001")

    assert Rate.model_validate(valid_rate_data).rate == Decimal("0.0001")


def test_rate_rejects_invalid_date(valid_rate_data: dict[str, object]) -> None:
    valid_rate_data["effective_date"] = "2026-13-01"

    assert_rejected(valid_rate_data, "effective_date")


@pytest.mark.parametrize(
    "field", ["effective_date", "currency_code", "rate", "table_no"]
)
def test_rate_requires_every_field(
    valid_rate_data: dict[str, object], field: str
) -> None:
    del valid_rate_data[field]

    assert_rejected(valid_rate_data, field)


def test_rate_cannot_be_changed(valid_rate_data: dict[str, object]) -> None:
    rate = Rate.model_validate(valid_rate_data)

    with pytest.raises(ValidationError):
        rate.rate = Decimal(1)
