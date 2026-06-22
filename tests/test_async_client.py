"""Tests for the asynchronous AsyncZeroExClient (HTTP fully mocked via respx)."""

from __future__ import annotations

from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
import respx

from zerox_swap import AsyncZeroExClient
from zerox_swap.exceptions import ZeroExAPIError, ZeroExRateLimitError
from zerox_swap.models import ChainsResponse, SwapParams, SwapResponse

from .conftest import BASE


def test_default_base_url() -> None:
    client = AsyncZeroExClient(api_key="k")
    assert client.base_url == BASE


@respx.mock
async def test_get_quote_hits_permit2_endpoint_and_parses(
    sample_params: SwapParams, quote_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    async with AsyncZeroExClient(api_key="k") as client:
        resp = await client.get_quote(sample_params)

    assert route.called
    assert isinstance(resp, SwapResponse)
    assert resp.buy_amount == "2461839961"
    assert resp.transaction is not None


@respx.mock
async def test_get_price_hits_permit2_price_endpoint(
    sample_params: SwapParams, price_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/permit2/price").mock(
        return_value=httpx.Response(200, json=price_body)
    )
    async with AsyncZeroExClient(api_key="k") as client:
        resp = await client.get_price(sample_params)

    assert route.called
    assert resp.transaction is None


@respx.mock
async def test_routing_allowance_holder(
    sample_params: SwapParams, quote_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/allowance-holder/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    async with AsyncZeroExClient(api_key="k") as client:
        await client.get_quote(sample_params, routing="allowance-holder")

    assert route.called


@respx.mock
async def test_invalid_routing_raises(sample_params: SwapParams) -> None:
    async with AsyncZeroExClient(api_key="k") as client:
        with pytest.raises(ValueError, match="routing"):
            await client.get_price(sample_params, routing="nope")  # type: ignore[arg-type]


@respx.mock
async def test_version_and_api_key_headers_sent(
    sample_params: SwapParams, quote_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    async with AsyncZeroExClient(api_key="secret") as client:
        await client.get_quote(sample_params)

    assert route.calls.last.request.headers["0x-version"] == "v2"
    assert route.calls.last.request.headers["0x-api-key"] == "secret"


@respx.mock
async def test_query_params_serialized(
    sample_params: SwapParams, quote_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(200, json=quote_body)
    )
    async with AsyncZeroExClient(api_key="k") as client:
        await client.get_quote(sample_params)

    sent = parse_qs(urlparse(str(route.calls.last.request.url)).query)
    assert sent["chainId"] == ["1"]
    assert sent["sellAmount"] == ["1000000000000000000"]


@respx.mock
async def test_get_chains_parses(chains_body: Dict[str, Any]) -> None:
    respx.get(f"{BASE}/swap/chains").mock(return_value=httpx.Response(200, json=chains_body))
    async with AsyncZeroExClient(api_key="k") as client:
        resp = await client.get_chains()

    assert isinstance(resp, ChainsResponse)
    assert resp.chains[0].chain_name == "Ethereum"


@respx.mock
async def test_http_error_raises_api_error(sample_params: SwapParams) -> None:
    respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(422, json={"message": "bad"})
    )
    async with AsyncZeroExClient(api_key="k") as client:
        with pytest.raises(ZeroExAPIError) as excinfo:
            await client.get_quote(sample_params)

    assert excinfo.value.status_code == 422


@respx.mock
async def test_429_retries_then_succeeds(
    sample_params: SwapParams, quote_body: Dict[str, Any]
) -> None:
    route = respx.get(f"{BASE}/swap/permit2/quote").mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "0"}),
            httpx.Response(200, json=quote_body),
        ]
    )
    async with AsyncZeroExClient(api_key="k", backoff_base=0.0) as client:
        resp = await client.get_quote(sample_params)

    assert route.call_count == 2
    assert resp.buy_amount == "2461839961"


@respx.mock
async def test_429_exhausts_retries_raises_rate_limit(sample_params: SwapParams) -> None:
    respx.get(f"{BASE}/swap/permit2/quote").mock(
        return_value=httpx.Response(429, headers={"Retry-After": "0"})
    )
    async with AsyncZeroExClient(api_key="k", max_retries=1, backoff_base=0.0) as client:
        with pytest.raises(ZeroExRateLimitError):
            await client.get_quote(sample_params)
