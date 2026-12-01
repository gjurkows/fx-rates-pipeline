import json
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from fx_rates_pipeline.core.models import Rate


class _NbpRate(BaseModel):
    code: str
    mid: Decimal


class _NbpTable(BaseModel):
    table: Literal["A"]
    no: str
    effective_date: Annotated[date, Field(alias="effectiveDate")]
    rates: list[_NbpRate]


_nbp_table_adapter = TypeAdapter(list[_NbpTable])


class ParseError(Exception):
    """NBP sent something that isn't a valid table A response."""


def parse_table_a(raw: str) -> list[Rate]:
    """Parse NBP's table A JSON into rates.

    Raises ParseError if the text isn't JSON or doesn't match table A.
    The original error is kept as the ParseError's __cause__.
    """
    try:
        data = json.loads(raw, parse_float=Decimal)
    except json.JSONDecodeError as error:
        # Only the start of the text: a full response can be many kilobytes.
        raise ParseError(
            f"NBP response is not JSON ({error.msg} at position {error.pos}), "
            f"starts with {raw[:40]!r}"
        ) from error

    try:
        nbp_table_list = _nbp_table_adapter.validate_python(data)
        rates = [
            Rate(
                effective_date=table.effective_date,
                currency_code=rate.code,
                rate=rate.mid,
                table_no=table.no,
            )
            for table in nbp_table_list
            for rate in table.rates
        ]
    except ValidationError as error:
        # The count and the first problem are enough for a log line;
        # the full list stays available in __cause__.
        first = error.errors()[0]
        location = ".".join(str(part) for part in first["loc"])
        raise ParseError(
            f"NBP response is not a valid table A: {error.error_count()} error(s), "
            f"first at {location}: {first['msg']}"
        ) from error

    return rates
