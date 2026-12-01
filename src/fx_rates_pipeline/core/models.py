from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Rate(BaseModel):
    model_config = ConfigDict(frozen=True)

    effective_date: date
    currency_code: Annotated[str, Field(pattern="^[A-Z]{3}$")]
    rate: Annotated[Decimal, Field(gt=0)]
    table_no: str
