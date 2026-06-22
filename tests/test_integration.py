"""Live integration smoke tests against the real 0x Swap API.

These are deselected by default (see ``addopts = "-m 'not integration'"`` in
pyproject.toml). The 0x API requires an API key on every endpoint, so these
tests skip unless ``ZEROX_API_KEY`` is set in the environment. Run them with::

    export ZEROX_API_KEY=your_key
    pytest -m integration
"""

from __future__ import annotations

import os

import pytest

from zerox_swap import AsyncZeroExClient, SwapParams, ZeroExClient

pytestmark = pytest.mark.integration

API_KEY = os.environ.get("ZEROX_API_KEY")
_skip_reason = "ZEROX_API_KEY not set; live integration tests skipped"

WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
TAKER = "0x47e2d28169738039755586743e2dfcf3bd643f86"


def _params() -> SwapParams:
    return SwapParams(
        chain_id=1,
        sell_token=WETH,
        buy_token=USDC,
        sell_amount="1000000000000000000",
        taker=TAKER,
    )


@pytest.mark.skipif(not API_KEY, reason=_skip_reason)
def test_live_get_chains() -> None:
    with ZeroExClient(api_key=API_KEY) as client:
        resp = client.get_chains()
    assert len(resp.chains) > 0
    assert any(c.chain_id == 1 for c in resp.chains)


@pytest.mark.skipif(not API_KEY, reason=_skip_reason)
def test_live_get_price() -> None:
    with ZeroExClient(api_key=API_KEY) as client:
        resp = client.get_price(_params())
    assert resp.liquidity_available is not None
    if resp.liquidity_available:
        assert resp.buy_amount is not None


@pytest.mark.skipif(not API_KEY, reason=_skip_reason)
async def test_live_async_get_price() -> None:
    async with AsyncZeroExClient(api_key=API_KEY) as client:
        resp = await client.get_price(_params())
    assert resp.liquidity_available is not None
