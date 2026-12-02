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
    def save(self, key: str, text: str) -> None: ...

    def load(self, key: str) -> str: ...
