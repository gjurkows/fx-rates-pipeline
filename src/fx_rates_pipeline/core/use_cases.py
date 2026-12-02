from datetime import date
from logging import getLogger

from fx_rates_pipeline.core.dates import raw_key
from fx_rates_pipeline.core.ports import RatesSource, RawStore

logger = getLogger(__name__)


def fetch_day(day: date, source: RatesSource, store: RawStore) -> str | None:
    """Fetch table A for `day` and save the raw text; return the key it saved.

    The text is saved unparsed under `raw_key(day)`, so running it again for
    the same day replaces the earlier copy. On a day with no table (a weekend
    or a holiday) nothing is saved: it logs "no data" and returns None.
    Errors from the source (a server error, a timeout) are not caught, so the
    caller sees the run fail and nothing is saved.
    """
    table_a = source.fetch_table_a(day)

    if table_a is None:
        logger.info(f"no data for {day}")
        return None

    key = raw_key(day)
    store.save(key, table_a)

    return key
