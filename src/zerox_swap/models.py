"""Pydantic models for 0x Swap API v2 requests and responses.

Response models accept the API's native ``camelCase`` field names and expose
ergonomic ``snake_case`` attributes in Python. They set ``extra="allow"`` so the
library keeps working as the 0x payload evolves: unknown fields are preserved on
``model_extra`` rather than raising.

A single :class:`SwapResponse` models all four swap endpoints (Permit2 and
AllowanceHolder, price and quote). Fields that only some variants return —
notably ``transaction`` (quote only) and ``permit2`` (Permit2 quote only) — are
optional and default to ``None``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

_REQUEST_CONFIG = ConfigDict(
    alias_generator=to_camel,
    populate_by_name=True,
    serialize_by_alias=True,
)
_RESPONSE_CONFIG = ConfigDict(
    alias_generator=to_camel,
    populate_by_name=True,
    extra="allow",
)


class SwapParams(BaseModel):
    """Query parameters shared by the price and quote endpoints.

    ``chain_id``, ``sell_token`` and ``buy_token`` are always required. Exactly
    one of ``sell_amount`` (exact-in) or ``buy_amount`` (exact-out) must be set.
    ``taker`` is required by the quote endpoints and optional for price.

    Use :meth:`to_query` to render these into the ``camelCase`` string-valued
    query mapping the API expects; unset optional fields are omitted entirely.

    Attributes:
        chain_id: EVM chain id the swap executes on (e.g. ``1`` for Ethereum
            mainnet, ``8453`` for Base). Serialized as ``chainId``.
        sell_token: Contract address of the token being sold. Serialized as
            ``sellToken``.
        buy_token: Contract address of the token being bought. Serialized as
            ``buyToken``.
        sell_amount: Amount of ``sell_token`` to sell, in base units (wei), as a
            decimal string. Set this for an exact-in swap. Serialized as
            ``sellAmount``.
        buy_amount: Amount of ``buy_token`` to buy, in base units, as a decimal
            string. Set this for an exact-out swap. Serialized as ``buyAmount``.
        taker: Address that holds the ``sell_token`` balance and the allowance.
            Required for quote, optional for price.
        tx_origin: External account that started the transaction, when the taker
            is a smart contract. Serialized as ``txOrigin``.
        recipient: Address that should receive the ``buy_token``.
        swap_fee_recipient: Wallet that collects the integrator trading fee.
            Serialized as ``swapFeeRecipient``.
        swap_fee_bps: Integrator fee in basis points. Serialized as
            ``swapFeeBps``.
        swap_fee_token: Token the integrator fee is collected in. Serialized as
            ``swapFeeToken``.
        trade_surplus_recipient: Address that receives any positive slippage.
            Serialized as ``tradeSurplusRecipient``.
        gas_price: Target gas price in wei, as a decimal string. Serialized as
            ``gasPrice``.
        slippage_bps: Maximum acceptable slippage in basis points (API default
            ``100``). Serialized as ``slippageBps``.
        excluded_sources: Comma-separated liquidity sources to exclude.
            Serialized as ``excludedSources``.
        sell_entire_balance: When ``"true"``, sell the taker's entire
            ``sell_token`` balance. Serialized as ``sellEntireBalance``.
    """

    model_config = _REQUEST_CONFIG

    chain_id: int = Field(description="EVM chain id the swap executes on.")
    sell_token: str = Field(description="Contract address of the token being sold.")
    buy_token: str = Field(description="Contract address of the token being bought.")
    sell_amount: Optional[str] = Field(
        default=None,
        description="Amount of sell_token in base units (wei) for an exact-in swap.",
    )
    buy_amount: Optional[str] = Field(
        default=None,
        description="Amount of buy_token in base units for an exact-out swap.",
    )
    taker: Optional[str] = Field(
        default=None,
        description="Address holding the sell_token balance and allowance (required for quote).",
    )
    tx_origin: Optional[str] = Field(
        default=None,
        description="External account that initiated the transaction for a smart-contract taker.",
    )
    recipient: Optional[str] = Field(
        default=None, description="Address that should receive the buy_token."
    )
    swap_fee_recipient: Optional[str] = Field(
        default=None, description="Wallet that collects the integrator trading fee."
    )
    swap_fee_bps: Optional[int] = Field(default=None, description="Integrator fee in basis points.")
    swap_fee_token: Optional[str] = Field(
        default=None, description="Token the integrator fee is collected in."
    )
    trade_surplus_recipient: Optional[str] = Field(
        default=None, description="Address that receives any positive slippage (trade surplus)."
    )
    gas_price: Optional[str] = Field(
        default=None, description="Target gas price in wei, as a decimal string."
    )
    slippage_bps: Optional[int] = Field(
        default=None, description="Maximum acceptable slippage in basis points (API default 100)."
    )
    excluded_sources: Optional[str] = Field(
        default=None, description="Comma-separated liquidity sources to exclude."
    )
    sell_entire_balance: Optional[str] = Field(
        default=None, description="When 'true', sell the taker's entire sell_token balance."
    )

    def to_query(self) -> Dict[str, str]:
        """Render the parameters as a ``camelCase`` string query mapping.

        Every value is stringified (the 0x API takes all query parameters as
        strings) and unset optional fields are omitted, so the query carries
        only the parameters the caller actually supplied.

        Returns:
            A mapping of ``camelCase`` parameter name to string value, suitable
            for passing directly as ``httpx`` request ``params``.
        """
        dumped = self.model_dump(by_alias=True, exclude_none=True)
        return {key: str(value) for key, value in dumped.items()}


class Fee(BaseModel):
    """A single fee line item.

    Attributes:
        amount: Fee amount in base units of ``token``, as a decimal string.
        token: Contract address of the token the fee is denominated in.
        type: Fee type, e.g. ``"volume"`` or ``"gas"``.
    """

    model_config = _RESPONSE_CONFIG

    amount: Optional[str] = Field(default=None, description="Fee amount in base units of token.")
    token: Optional[str] = Field(
        default=None, description="Contract address the fee is denominated in."
    )
    type: Optional[str] = Field(default=None, description="Fee type, e.g. 'volume' or 'gas'.")


class Fees(BaseModel):
    """Breakdown of the fees applied to a swap.

    Attributes:
        integrator_fee: Fee charged by the integrator, or ``None`` when not set.
            Serialized as ``integratorFee``.
        zero_ex_fee: The 0x protocol fee, or ``None`` when not charged.
            Serialized as ``zeroExFee``.
        gas_fee: Estimated gas fee component, or ``None``. Serialized as
            ``gasFee``.
    """

    model_config = _RESPONSE_CONFIG

    integrator_fee: Optional[Fee] = Field(
        default=None, description="Fee charged by the integrator, if any."
    )
    zero_ex_fee: Optional[Fee] = Field(default=None, description="The 0x protocol fee, if charged.")
    gas_fee: Optional[Fee] = Field(default=None, description="Estimated gas fee component, if any.")


class Allowance(BaseModel):
    """An ERC-20 allowance issue the taker must resolve before swapping.

    Attributes:
        actual: The taker's current allowance for ``spender``, as a decimal
            string.
        spender: Contract that must be granted an allowance (the allowance
            target).
    """

    model_config = _RESPONSE_CONFIG

    actual: Optional[str] = Field(
        default=None, description="Current allowance, as a decimal string."
    )
    spender: Optional[str] = Field(
        default=None, description="Contract that must be granted the allowance."
    )


class Balance(BaseModel):
    """A token balance issue the taker must resolve before swapping.

    Attributes:
        token: Contract address of the token whose balance is short.
        actual: The taker's current balance, as a decimal string.
        expected: The balance required for the swap, as a decimal string.
    """

    model_config = _RESPONSE_CONFIG

    token: Optional[str] = Field(default=None, description="Token whose balance is short.")
    actual: Optional[str] = Field(default=None, description="Current balance, as a decimal string.")
    expected: Optional[str] = Field(
        default=None, description="Balance required for the swap, as a decimal string."
    )


class Issues(BaseModel):
    """Problems that would block execution of the quoted swap.

    Attributes:
        allowance: An allowance shortfall, or ``None`` when allowance is
            sufficient.
        balance: A balance shortfall, or ``None`` when balance is sufficient.
        simulation_incomplete: ``True`` when 0x could not fully simulate the
            swap. Serialized as ``simulationIncomplete``.
        invalid_sources_passed: Liquidity sources passed by the caller that the
            API rejected. Serialized as ``invalidSourcesPassed``.
    """

    model_config = _RESPONSE_CONFIG

    allowance: Optional[Allowance] = Field(default=None, description="Allowance shortfall, if any.")
    balance: Optional[Balance] = Field(default=None, description="Balance shortfall, if any.")
    simulation_incomplete: Optional[bool] = Field(
        default=None, description="True when 0x could not fully simulate the swap."
    )
    invalid_sources_passed: Optional[List[str]] = Field(
        default=None, description="Caller-supplied liquidity sources the API rejected."
    )


class Eip712(BaseModel):
    """The EIP-712 typed-data payload the taker signs for a Permit2 swap.

    Attributes:
        types: Map of EIP-712 struct names to their field definitions.
        domain: The EIP-712 domain separator object.
        message: The message values to sign.
        primary_type: Name of the primary EIP-712 type. Serialized as
            ``primaryType``.
    """

    model_config = _RESPONSE_CONFIG

    types: Optional[Dict[str, Any]] = Field(default=None, description="EIP-712 struct definitions.")
    domain: Optional[Dict[str, Any]] = Field(
        default=None, description="EIP-712 domain separator object."
    )
    message: Optional[Dict[str, Any]] = Field(default=None, description="Message values to sign.")
    primary_type: Optional[str] = Field(
        default=None, description="Name of the primary EIP-712 type."
    )


class Permit2(BaseModel):
    """Permit2 signing data, present only on Permit2 quote responses.

    The taker signs :attr:`eip712` and submits the signature alongside the
    transaction calldata.

    Attributes:
        type: The permit type, typically ``"Permit2"``.
        hash: Hash of the typed data to sign, when provided.
        eip712: The EIP-712 typed-data payload to sign.
    """

    model_config = _RESPONSE_CONFIG

    type: Optional[str] = Field(default=None, description="Permit type, typically 'Permit2'.")
    hash: Optional[str] = Field(default=None, description="Hash of the typed data to sign.")
    eip712: Optional[Eip712] = Field(
        default=None, description="EIP-712 typed-data payload to sign."
    )


class Fill(BaseModel):
    """A single hop in the routed swap.

    Attributes:
        from_: Input token contract address for this hop. Aliased to ``from``
            (a Python keyword).
        to: Output token contract address for this hop.
        source: Name of the liquidity source for this hop (e.g.
            ``"Uniswap_V3"``).
        proportion_bps: Share of the swap routed through this fill, in basis
            points. Serialized as ``proportionBps``.
    """

    model_config = _RESPONSE_CONFIG

    from_: Optional[str] = Field(
        default=None, alias="from", description="Input token address for this hop."
    )
    to: Optional[str] = Field(default=None, description="Output token address for this hop.")
    source: Optional[str] = Field(default=None, description="Liquidity source for this hop.")
    proportion_bps: Optional[str] = Field(
        default=None, description="Share of the swap routed through this fill, in basis points."
    )


class RouteToken(BaseModel):
    """A token referenced by the route.

    Attributes:
        address: Contract address of the token.
        symbol: Token symbol, when known.
    """

    model_config = _RESPONSE_CONFIG

    address: Optional[str] = Field(default=None, description="Contract address of the token.")
    symbol: Optional[str] = Field(default=None, description="Token symbol, when known.")


class Route(BaseModel):
    """The liquidity route used to fill the swap.

    Attributes:
        fills: Ordered hops that make up the route.
        tokens: Tokens referenced by the route's fills.
    """

    model_config = _RESPONSE_CONFIG

    fills: List[Fill] = Field(default_factory=list, description="Ordered hops in the route.")
    tokens: List[RouteToken] = Field(
        default_factory=list, description="Tokens referenced by the route."
    )


class TokenTax(BaseModel):
    """Transfer-tax metadata for a token (relevant for fee-on-transfer tokens).

    Attributes:
        buy_tax_bps: Tax applied on buys, in basis points. Serialized as
            ``buyTaxBps``.
        sell_tax_bps: Tax applied on sells, in basis points. Serialized as
            ``sellTaxBps``.
        transfer_tax_bps: Tax applied on transfers, in basis points. Serialized
            as ``transferTaxBps``.
    """

    model_config = _RESPONSE_CONFIG

    buy_tax_bps: Optional[str] = Field(
        default=None, description="Tax applied on buys, in basis points."
    )
    sell_tax_bps: Optional[str] = Field(
        default=None, description="Tax applied on sells, in basis points."
    )
    transfer_tax_bps: Optional[str] = Field(
        default=None, description="Tax applied on transfers, in basis points."
    )


class TokenMetadata(BaseModel):
    """Tax metadata for the buy and sell tokens of a swap.

    Attributes:
        buy_token: Tax metadata for the token being bought. Serialized as
            ``buyToken``.
        sell_token: Tax metadata for the token being sold. Serialized as
            ``sellToken``.
    """

    model_config = _RESPONSE_CONFIG

    buy_token: Optional[TokenTax] = Field(
        default=None, description="Tax metadata for the buy token."
    )
    sell_token: Optional[TokenTax] = Field(
        default=None, description="Tax metadata for the sell token."
    )


class Transaction(BaseModel):
    """The signable transaction returned by the quote endpoints.

    Present on quote responses only; price responses omit it.

    Attributes:
        to: Contract to send the transaction to (the 0x settlement contract).
        data: ABI-encoded calldata for the swap.
        gas: Estimated gas limit, as a decimal string.
        gas_price: Suggested gas price in wei, as a decimal string. Serialized
            as ``gasPrice``.
        value: Native-token value to send with the transaction (non-zero only
            when selling the native asset), as a decimal string.
    """

    model_config = _RESPONSE_CONFIG

    to: Optional[str] = Field(default=None, description="Contract to send the transaction to.")
    data: Optional[str] = Field(default=None, description="ABI-encoded calldata for the swap.")
    gas: Optional[str] = Field(
        default=None, description="Estimated gas limit, as a decimal string."
    )
    gas_price: Optional[str] = Field(
        default=None, description="Suggested gas price in wei, as a decimal string."
    )
    value: Optional[str] = Field(
        default=None, description="Native-token value to send with the transaction."
    )


class SwapResponse(BaseModel):
    """A 0x Swap API v2 price or quote response.

    One model covers all four swap endpoints. ``liquidity_available`` indicates
    whether a route was found: when ``False`` the rest of the response is mostly
    empty. ``transaction`` is present only for quote responses, and ``permit2``
    only for Permit2 quote responses.

    Attributes:
        liquidity_available: Whether tradable liquidity was found for the swap.
            Serialized as ``liquidityAvailable``.
        block_number: Block number the quote was computed against. Serialized as
            ``blockNumber``.
        buy_amount: Amount of ``buy_token`` to be received, in base units.
            Serialized as ``buyAmount``.
        buy_token: Contract address of the token being bought. Serialized as
            ``buyToken``.
        sell_amount: Amount of ``sell_token`` being sold, in base units.
            Serialized as ``sellAmount``.
        sell_token: Contract address of the token being sold. Serialized as
            ``sellToken``.
        min_buy_amount: Minimum ``buy_token`` amount after slippage, in base
            units. Serialized as ``minBuyAmount``.
        total_network_fee: Estimated network (gas) fee in native token wei.
            Serialized as ``totalNetworkFee``.
        allowance_target: Contract that must be granted an ERC-20 allowance.
            Serialized as ``allowanceTarget``.
        mode: Swap mode, ``"exact-in"`` or ``"exact-out"``.
        gas: Estimated gas limit, as a decimal string.
        gas_price: Suggested gas price in wei, as a decimal string. Serialized
            as ``gasPrice``.
        zid: Unique 0x identifier for the request.
        fees: Breakdown of the fees applied.
        issues: Allowance/balance/simulation issues that would block execution.
        permit2: Permit2 signing data (Permit2 quote responses only).
        route: The liquidity route used to fill the swap.
        token_metadata: Transfer-tax metadata for the buy and sell tokens.
            Serialized as ``tokenMetadata``.
        transaction: The signable transaction (quote responses only).
    """

    model_config = _RESPONSE_CONFIG

    liquidity_available: Optional[bool] = Field(
        default=None, description="Whether tradable liquidity was found for the swap."
    )
    block_number: Optional[str] = Field(
        default=None, description="Block number the quote was computed against."
    )
    buy_amount: Optional[str] = Field(
        default=None, description="Amount of buy_token to be received, in base units."
    )
    buy_token: Optional[str] = Field(
        default=None, description="Contract address of the token being bought."
    )
    sell_amount: Optional[str] = Field(
        default=None, description="Amount of sell_token being sold, in base units."
    )
    sell_token: Optional[str] = Field(
        default=None, description="Contract address of the token being sold."
    )
    min_buy_amount: Optional[str] = Field(
        default=None, description="Minimum buy_token amount after slippage, in base units."
    )
    total_network_fee: Optional[str] = Field(
        default=None, description="Estimated network (gas) fee in native token wei."
    )
    allowance_target: Optional[str] = Field(
        default=None, description="Contract that must be granted an ERC-20 allowance."
    )
    mode: Optional[str] = Field(default=None, description="Swap mode, 'exact-in' or 'exact-out'.")
    gas: Optional[str] = Field(
        default=None, description="Estimated gas limit, as a decimal string."
    )
    gas_price: Optional[str] = Field(
        default=None, description="Suggested gas price in wei, as a decimal string."
    )
    zid: Optional[str] = Field(default=None, description="Unique 0x identifier for the request.")
    fees: Optional[Fees] = Field(default=None, description="Breakdown of the fees applied.")
    issues: Optional[Issues] = Field(
        default=None, description="Issues that would block execution of the swap."
    )
    permit2: Optional[Permit2] = Field(
        default=None, description="Permit2 signing data (Permit2 quote responses only)."
    )
    route: Optional[Route] = Field(
        default=None, description="The liquidity route used to fill the swap."
    )
    token_metadata: Optional[TokenMetadata] = Field(
        default=None, description="Transfer-tax metadata for the buy and sell tokens."
    )
    transaction: Optional[Transaction] = Field(
        default=None, description="The signable transaction (quote responses only)."
    )


class Chain(BaseModel):
    """A chain supported by the 0x Swap API.

    Attributes:
        chain_id: EVM chain id. Serialized as ``chainId``.
        chain_name: Human-readable chain name. Serialized as ``chainName``.
    """

    model_config = _RESPONSE_CONFIG

    chain_id: Optional[int] = Field(default=None, description="EVM chain id.")
    chain_name: Optional[str] = Field(default=None, description="Human-readable chain name.")


class ChainsResponse(BaseModel):
    """Response of the ``GET /swap/chains`` endpoint.

    Attributes:
        chains: The chains the Swap API supports.
        zid: Unique 0x identifier for the request.
    """

    model_config = _RESPONSE_CONFIG

    chains: List[Chain] = Field(default_factory=list, description="Supported chains.")
    zid: Optional[str] = Field(default=None, description="Unique 0x identifier for the request.")
