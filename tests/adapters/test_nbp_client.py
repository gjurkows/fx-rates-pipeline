from datetime import date

import pytest
from httpx import (
    Client,
    HTTPStatusError,
    MockTransport,
    ReadTimeout,
    Request,
    Response,
    TimeoutException,
)

from fx_rates_pipeline.adapters.nbp_client import NbpClient
from fx_rates_pipeline.core.ports import RatesSource


def test_nbp_client_returns_raw_text_for_working_day(table_a_day: str) -> None:

    def handler(request: Request) -> Response:
        return Response(200, text=table_a_day)

    transport = MockTransport(handler)

    with Client(transport=transport) as http:
        client = NbpClient(http=http)
        table_a = client.fetch_table_a(day=date(2026, 12, 1))

    assert table_a == table_a_day


def test_nbp_client_asks_for_the_given_date(table_a_day: str) -> None:
    requests: list[Request] = []

    def handler(request: Request) -> Response:
        requests.append(request)
        return Response(200, text=table_a_day)

    transport = MockTransport(handler)

    with Client(transport=transport) as http:
        client = NbpClient(http=http)
        client.fetch_table_a(day=date(2026, 12, 1))

    assert len(requests) == 1
    assert requests[0].url.path == "/api/exchangerates/tables/A/2026-12-01/"
    assert requests[0].url.params["format"] == "json"


def test_nbp_client_returns_none_when_nbp_has_no_data(table_a_no_data: str) -> None:

    def handler(request: Request) -> Response:
        return Response(404, text=table_a_no_data)

    transport = MockTransport(handler)

    with Client(transport=transport) as http:
        client = NbpClient(http=http)
        result = client.fetch_table_a(day=date(2026, 11, 29))

    assert result is None


def test_nbp_client_raises_on_404_for_wrong_url() -> None:

    def handler(request: Request) -> Response:
        return Response(404, text="\ufeff404 NotFound")

    transport = MockTransport(handler)

    with Client(transport=transport) as http:
        client = NbpClient(http=http)

        with pytest.raises(HTTPStatusError):
            client.fetch_table_a(day=date(2026, 11, 29))


def test_nbp_client_raises_on_server_error() -> None:

    def handler(request: Request) -> Response:
        return Response(500, text="")

    transport = MockTransport(handler)

    with Client(transport=transport) as http:
        client = NbpClient(http=http)

        with pytest.raises(HTTPStatusError):
            client.fetch_table_a(day=date(2026, 11, 29))


def test_nbp_client_raises_on_timeout() -> None:

    def handler(request: Request) -> Response:
        raise ReadTimeout("NBP took too long", request=request)

    transport = MockTransport(handler)

    with Client(transport=transport) as http:
        client = NbpClient(http=http)

        with pytest.raises(TimeoutException):
            client.fetch_table_a(day=date(2026, 12, 1))


def test_nbp_client_fits_rates_source() -> None:
    # mypy does the real check here, not pytest: assigning an NbpClient to a
    # variable typed as the port fails type checking if fetch_table_a's
    # signature doesn't match RatesSource. pytest only shows that it runs.
    with Client(transport=MockTransport(lambda request: Response(200))) as http:
        source: RatesSource = NbpClient(http=http)

    assert isinstance(source, NbpClient)
