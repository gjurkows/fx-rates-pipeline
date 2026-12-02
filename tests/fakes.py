from datetime import date


class FakeRatesSource:
    """Returns the text it was given (None: no data) and records the days asked."""

    def __init__(self, text: str | None) -> None:
        self.asked_days: list[date] = []
        self.text = text

    def fetch_table_a(self, day: date) -> str | None:
        self.asked_days.append(day)
        return self.text


class FailingRatesSource:
    """Raises like NbpClient does on a server error or a timeout."""

    def fetch_table_a(self, day: date) -> str | None:
        raise RuntimeError("NBP is down")


class InMemoryRawStore:
    """A RawStore in a dict, so tests can see exactly what was saved."""

    def __init__(self) -> None:
        self.saved: dict[str, str] = {}

    def save(self, key: str, text: str) -> None:
        self.saved[key] = text

    def load(self, key: str) -> str:
        return self.saved[key]
