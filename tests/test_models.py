"""Tests for the pydantic models (validation, aliases, tolerance)."""

from __future__ import annotations

from zerox_swap.models import (
    ChainsResponse,
    SwapParams,
    SwapResponse,
)

# A trimmed but representative permit2 /quote response from the 0x docs.
QUOTE_RESPONSE = {
    "blockNumber": "20688213",
    "buyAmount": "2461839961",
    "buyToken": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
    "sellAmount": "1000000000000000000",
    "sellToken": "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
    "minBuyAmount": "2437221561",
    "liquidityAvailable": True,
    "totalNetworkFee": "1393685363710632",
    "zid": "0x1111111111111111111111111111111111111111",
    "allowanceTarget": "0x0000000000001ff3684f28c67538d4d072c22734",
    "fees": {
        "integratorFee": None,
        "zeroExFee": {
            "amount": "369275",
            "token": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
            "type": "volume",
        },
        "gasFee": None,
    },
    "issues": {
        "allowance": {
            "actual": "0",
            "spender": "0x0000000000001ff3684f28c67538d4d072c22734",
        },
        "balance": {
            "token": "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
            "actual": "0",
            "expected": "1000000000000000000",
        },
        "simulationIncomplete": False,
        "invalidSourcesPassed": [],
    },
    "permit2": {
        "type": "Permit2",
        "hash": "0xabc",
        "eip712": {
            "types": {"PermitTransferFrom": []},
            "domain": {"name": "Permit2"},
            "message": {"nonce": "200"},
            "primaryType": "PermitTransferFrom",
        },
    },
    "route": {
        "fills": [
            {
                "from": "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
                "to": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
                "source": "Uniswap_V3",
                "proportionBps": "10000",
            }
        ],
        "tokens": [
            {"address": "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2", "symbol": "WETH"},
            {"address": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "symbol": "USDC"},
        ],
    },
    "tokenMetadata": {
        "buyToken": {"buyTaxBps": "0", "sellTaxBps": "0"},
        "sellToken": {"buyTaxBps": "0", "sellTaxBps": "0"},
    },
    "transaction": {
        "to": "0x0000000000001ff3684f28c67538d4d072c22734",
        "data": "0xdeadbeef",
        "gas": "288079",
        "gasPrice": "4837860510",
        "value": "0",
    },
}


def test_parses_full_quote_response() -> None:
    resp = SwapResponse.model_validate(QUOTE_RESPONSE)

    assert resp.liquidity_available is True
    assert resp.buy_amount == "2461839961"
    assert resp.sell_amount == "1000000000000000000"
    assert resp.block_number == "20688213"
    assert resp.allowance_target == "0x0000000000001ff3684f28c67538d4d072c22734"


def test_parses_nested_fees() -> None:
    resp = SwapResponse.model_validate(QUOTE_RESPONSE)

    assert resp.fees is not None
    assert resp.fees.integrator_fee is None
    assert resp.fees.zero_ex_fee is not None
    assert resp.fees.zero_ex_fee.amount == "369275"
    assert resp.fees.zero_ex_fee.type == "volume"


def test_parses_nested_issues() -> None:
    resp = SwapResponse.model_validate(QUOTE_RESPONSE)

    assert resp.issues is not None
    assert resp.issues.allowance is not None
    assert resp.issues.allowance.spender == "0x0000000000001ff3684f28c67538d4d072c22734"
    assert resp.issues.balance is not None
    assert resp.issues.balance.expected == "1000000000000000000"
    assert resp.issues.simulation_incomplete is False


def test_parses_permit2_eip712() -> None:
    resp = SwapResponse.model_validate(QUOTE_RESPONSE)

    assert resp.permit2 is not None
    assert resp.permit2.type == "Permit2"
    assert resp.permit2.eip712 is not None
    assert resp.permit2.eip712.primary_type == "PermitTransferFrom"
    assert resp.permit2.eip712.domain == {"name": "Permit2"}


def test_parses_route_fills_and_tokens() -> None:
    resp = SwapResponse.model_validate(QUOTE_RESPONSE)

    assert resp.route is not None
    assert len(resp.route.fills) == 1
    assert resp.route.fills[0].source == "Uniswap_V3"
    assert resp.route.fills[0].proportion_bps == "10000"
    assert resp.route.tokens[0].symbol == "WETH"


def test_parses_token_metadata_taxes() -> None:
    resp = SwapResponse.model_validate(QUOTE_RESPONSE)

    assert resp.token_metadata is not None
    assert resp.token_metadata.buy_token is not None
    assert resp.token_metadata.buy_token.buy_tax_bps == "0"


def test_parses_transaction() -> None:
    resp = SwapResponse.model_validate(QUOTE_RESPONSE)

    assert resp.transaction is not None
    assert resp.transaction.to == "0x0000000000001ff3684f28c67538d4d072c22734"
    assert resp.transaction.data == "0xdeadbeef"
    assert resp.transaction.value == "0"


def test_price_response_omits_transaction_and_permit2() -> None:
    # A price response (and allowance-holder) has neither transaction nor permit2.
    body = {k: v for k, v in QUOTE_RESPONSE.items() if k not in ("transaction", "permit2")}
    resp = SwapResponse.model_validate(body)

    assert resp.transaction is None
    assert resp.permit2 is None
    assert resp.buy_amount == "2461839961"


def test_no_liquidity_minimal_response() -> None:
    # When no route exists, the API returns liquidityAvailable=false and little else.
    resp = SwapResponse.model_validate({"liquidityAvailable": False, "zid": "0xdead"})

    assert resp.liquidity_available is False
    assert resp.zid == "0xdead"
    assert resp.buy_amount is None
    assert resp.route is None


def test_response_tolerates_unknown_fields() -> None:
    # extra="allow": a future field must not break parsing.
    resp = SwapResponse.model_validate(
        {"liquidityAvailable": True, "someBrandNewField": {"nested": 1}}
    )

    assert resp.liquidity_available is True
    assert resp.model_extra is not None
    assert resp.model_extra["someBrandNewField"] == {"nested": 1}


def test_chains_response() -> None:
    resp = ChainsResponse.model_validate(
        {
            "chains": [
                {"chainId": 1, "chainName": "Ethereum"},
                {"chainId": 137, "chainName": "Polygon"},
            ],
            "zid": "0xfeed",
        }
    )

    assert len(resp.chains) == 2
    assert resp.chains[0].chain_id == 1
    assert resp.chains[0].chain_name == "Ethereum"
    assert resp.zid == "0xfeed"


def test_swap_params_serializes_to_camel_case_query() -> None:
    params = SwapParams(
        chain_id=1,
        sell_token="0xWETH",
        buy_token="0xUSDC",
        sell_amount="1000000000000000000",
        taker="0xTaker",
        slippage_bps=50,
    )
    query = params.to_query()

    assert query["chainId"] == "1"
    assert query["sellToken"] == "0xWETH"
    assert query["buyToken"] == "0xUSDC"
    assert query["sellAmount"] == "1000000000000000000"
    assert query["taker"] == "0xTaker"
    assert query["slippageBps"] == "50"
    # Unset optional fields must be omitted entirely from the query string.
    assert "buyAmount" not in query
    assert "gasPrice" not in query


def test_swap_params_omits_none_amount() -> None:
    # Exactly one of sell_amount / buy_amount is set; the other is omitted.
    params = SwapParams(
        chain_id=8453,
        sell_token="0xA",
        buy_token="0xB",
        buy_amount="500",
    )
    query = params.to_query()

    assert query["buyAmount"] == "500"
    assert "sellAmount" not in query
    assert "taker" not in query
