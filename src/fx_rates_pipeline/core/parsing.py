import json
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter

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


def parse_table_a(raw: str) -> list[Rate]:
    """Parse NBP's table A JSON into rates"""
    data = json.loads(raw, parse_float=Decimal)
    nbp_table_list = _nbp_table_adapter.validate_python(data)

    return [
        Rate(
            effective_date=table.effective_date,
            currency_code=rate.code,
            rate=rate.mid,
            table_no=table.no,
        )
        for table in nbp_table_list
        for rate in table.rates
    ]
