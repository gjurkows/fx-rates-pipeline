from datetime import date
from http import HTTPStatus
from typing import Final

from httpx import Client

API_URL: Final = "https://api.nbp.pl/api/exchangerates/tables/A"


class NbpClient:
    """RatesSource backed by NBP's public API."""

    def __init__(self, http: Client) -> None:
        self._http = http

    def fetch_table_a(self, day: date) -> str | None:
        response = self._http.get(
            f"{API_URL}/{day.isoformat()}/", params={"format": "json"}
        )

        if (
            response.status_code == HTTPStatus.NOT_FOUND
            and "Brak danych" in response.text
        ):
            return None

        response.raise_for_status()

        return response.text
