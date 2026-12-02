from datetime import date
from typing import Protocol


class RatesSource(Protocol):
    """Where NBP's exchange rate tables come from.

    The core asks for one day's table A and gets the text exactly as the
    source sent it, so the raw response can be stored before anything
    parses it.
    """

    def fetch_table_a(self, day: date) -> str | None:
        """Return table A for `day` as raw JSON text, or None if there is none.

        None means the source has no table for that day (a weekend or a
        holiday). That is a normal answer, not an error. Anything else that
        goes wrong (a wrong address, a server error, a timeout) raises.
        """
        ...


class RawStore(Protocol):
    """Where raw responses are kept between fetching and processing.

    Plain storage: text under a key such as
    "nbp/table-a/2026/12/2026-12-01.json". The store doesn't know what the
    key means; `raw_key` in `core/dates.py` builds it.
    """

    def save(self, key: str, text: str) -> None:
        """Store `text` under `key`, exactly as given.

        Saving the same key again replaces the earlier text, so running a
        fetch twice for one day leaves one copy. Other keys are untouched.
        """
        ...

    def load(self, key: str) -> str:
        """Return the text last saved under `key`.

        Raises if nothing was saved under that key: a missing raw file is a
        bug or a lost file, never a normal answer.
        """
        ...
