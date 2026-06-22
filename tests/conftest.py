"""Shared test fixtures and sample payloads."""

from __future__ import annotations

from typing import Any, Dict

import pytest

from zerox_swap.models import SwapParams

BASE = "https://api.0x.org"

WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
TAKER = "0x47e2d28169738039755586743e2dfcf3bd643f86"


@pytest.fixture
def sample_params() -> SwapParams:
    """A minimal exact-in swap of 1 WETH -> USDC on Ethereum mainnet."""
    return SwapParams(
        chain_id=1,
        sell_token=WETH,
        buy_token=USDC,
        sell_amount="1000000000000000000",
        taker=TAKER,
    )


@pytest.fixture
def quote_body() -> Dict[str, Any]:
    """A representative permit2 quote response body."""
    return {
        "blockNumber": "20688213",
        "buyAmount": "2461839961",
        "buyToken": USDC,
        "sellAmount": "1000000000000000000",
        "sellToken": WETH,
        "minBuyAmount": "2437221561",
        "liquidityAvailable": True,
        "totalNetworkFee": "1393685363710632",
        "zid": "0xabc",
        "allowanceTarget": "0x0000000000001ff3684f28c67538d4d072c22734",
        "permit2": {"type": "Permit2", "eip712": {"primaryType": "PermitTransferFrom"}},
        "transaction": {
            "to": "0x0000000000001ff3684f28c67538d4d072c22734",
            "data": "0xdeadbeef",
            "value": "0",
        },
    }


@pytest.fixture
def price_body() -> Dict[str, Any]:
    """A representative price response body (no transaction, no permit2)."""
    return {
        "buyAmount": "2461839961",
        "buyToken": USDC,
        "sellAmount": "1000000000000000000",
        "sellToken": WETH,
        "liquidityAvailable": True,
        "zid": "0xdef",
    }


@pytest.fixture
def chains_body() -> Dict[str, Any]:
    return {
        "chains": [
            {"chainId": 1, "chainName": "Ethereum"},
            {"chainId": 8453, "chainName": "Base"},
        ],
        "zid": "0xfeed",
    }
