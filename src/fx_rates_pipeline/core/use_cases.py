from datetime import date
from logging import getLogger

from fx_rates_pipeline.core.dates import raw_key
from fx_rates_pipeline.core.ports import RatesSource, RawStore

logger = getLogger(__name__)


def fetch_day(day: date, source: RatesSource, store: RawStore) -> str | None:
    table_a = source.fetch_table_a(day)

    if table_a is None:
        logger.info(f"no data for {day}")
        return None

    key = raw_key(day)
    store.save(key, table_a)

    return key
