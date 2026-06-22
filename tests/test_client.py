"""Tests for the synchronous ZeroExClient (HTTP fully mocked via respx)."""

from __future__ import annotations

from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import respx

from zerox_swap import ZeroExClient
from zerox_swap.exceptions import ZeroExAPIError, ZeroExRateLimitError
from zerox_swap.models import ChainsResponse, SwapParams, SwapResponse

from .conftest import BASE


def test_default_base_url() -> None:
    client = ZeroExClient(api_key="k")
    assert client.base_url == BASE


def test_base_url_is_configurable() -> None:
    client = ZeroExClient(api_key="k", base_url="https://proxy.example.com/")
    assert client.base_url == "https://proxy.example.com"


@respx.mock
def test_get_quote_hits_permit2_endpoint_and_parses(
    sample_params: SwapParams, quote_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    with ZeroExClient(api_key="k") as client:
        resp = client.get_quote(sample_params)

    assert route.called
    assert isinstance(resp, SwapResponse)
    assert resp.buy_amount == "2461839961"
    assert resp.transaction is not None
    assert resp.transaction.to == "0x0000000000001ff3684f28c67538d4d072c22734"
    assert resp.permit2 is not None


@respx.mock
def test_get_price_hits_permit2_price_endpoint(
    sample_params: SwapParams, price_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/permit2/price").mock(
        return_value=httpx.Response(200, json=price_body)
    )
    with ZeroExClient(api_key="k") as client:
        resp = client.get_price(sample_params)

    assert route.called
    assert resp.buy_amount == "2461839961"
    assert resp.transaction is None


@respx.mock
def test_routing_allowance_holder_quote_endpoint(
    sample_params: SwapParams, quote_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/allowance-holder/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    with ZeroExClient(api_key="k") as client:
        client.get_quote(sample_params, routing="allowance-holder")

    assert route.called


@respx.mock
def test_routing_allowance_holder_price_endpoint(
    sample_params: SwapParams, price_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/allowance-holder/price").mock(
        return_value=httpx.Response(200, json=price_body)
    )
    with ZeroExClient(api_key="k") as client:
        client.get_price(sample_params, routing="allowance-holder")

    assert route.called


@respx.mock
def test_invalid_routing_raises(sample_params: SwapParams) -> None:
    with ZeroExClient(api_key="k") as client:
        with pytest.raises(ValueError, match="routing"):
            client.get_quote(sample_params, routing="bogus")  # type: ignore[arg-type]


@respx.mock
def test_version_header_sent_on_every_request(
    sample_params: SwapParams, quote_body: Dict[str, Any], chains_body: Dict[str, Any]
) -> None:
    quote_route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    chains_route = respx.get(f"{BASE}/swap/chains").mock(
        return_value=httpx.Response(200, json=chains_body)
    )
    with ZeroExClient(api_key="k") as client:
        client.get_quote(sample_params)
        client.get_chains()

    assert quote_route.calls.last.request.headers["0x-version"] == "v2"
    assert chains_route.calls.last.request.headers["0x-version"] == "v2"


@respx.mock
def test_api_key_header_sent(sample_params: SwapParams, quote_body: Dict[str, Any]) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    with ZeroExClient(api_key="secret-key") as client:
        client.get_quote(sample_params)

    assert route.calls.last.request.headers["0x-api-key"] == "secret-key"


@respx.mock
def test_query_params_serialized(sample_params: SwapParams, quote_body: Dict[str, Any]) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    with ZeroExClient(api_key="k") as client:
        client.get_quote(sample_params)

    sent = parse_qs(urlparse(str(route.calls.last.request.url)).query)
    assert sent["chainId"] == ["1"]
    assert sent["sellToken"] == [sample_params.sell_token]
    assert sent["buyToken"] == [sample_params.buy_token]
    assert sent["sellAmount"] == ["1000000000000000000"]
    assert sent["taker"] == [sample_params.taker]
    assert "buyAmount" not in sent


@respx.mock
def test_get_chains_parses(chains_body: Dict[str, Any]) -> None:
    respx.get(f"{BASE}/swap/chains").mock(return_value=httpx.Response(200, json=chains_body))
    with ZeroExClient(api_key="k") as client:
        resp = client.get_chains()

    assert isinstance(resp, ChainsResponse)
    assert resp.chains[1].chain_id == 8453
    assert resp.chains[1].chain_name == "Base"


@respx.mock
def test_http_error_raises_api_error(sample_params: SwapParams) -> None:
    respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(400, json={"name": "INVALID", "message": "bad token"})
    )
    with ZeroExClient(api_key="k") as client:
        with pytest.raises(ZeroExAPIError) as excinfo:
            client.get_quote(sample_params)

    assert excinfo.value.status_code == 400
    assert excinfo.value.body == {"name": "INVALID", "message": "bad token"}


@respx.mock
def test_401_without_key_raises_api_error(sample_params: SwapParams) -> None:
    respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(401, json={"message": "unauthorized"})
    )
    with ZeroExClient() as client:  # no api key
        with pytest.raises(ZeroExAPIError) as excinfo:
            client.get_quote(sample_params)

    assert excinfo.value.status_code == 401


@respx.mock
def test_429_retries_then_succeeds(sample_params: SwapParams, quote_body: Dict[str, Any]) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "0"}),
            httpx.Response(200, json=quote_body),
        ]
    )
    with ZeroExClient(api_key="k", backoff_base=0.0) as client:
        resp = client.get_quote(sample_params)

    assert route.call_count == 2
    assert resp.buy_amount == "2461839961"


@respx.mock
def test_429_exhausts_retries_raises_rate_limit(sample_params: SwapParams) -> None:
    respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(429, headers={"Retry-After": "0"})
    )
    with ZeroExClient(api_key="k", max_retries=2, backoff_base=0.0) as client:
        with pytest.raises(ZeroExRateLimitError) as excinfo:
            client.get_quote(sample_params)

    assert excinfo.value.status_code == 429
