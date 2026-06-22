# zerox-swap-py

[![CI](https://github.com/robertruben98/zerox-swap-py/actions/workflows/ci.yml/badge.svg)](https://github.com/robertruben98/zerox-swap-py/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/zerox-swap-py.svg)](https://pypi.org/project/zerox-swap-py/)
[![Python versions](https://img.shields.io/pypi/pyversions/zerox-swap-py.svg)](https://pypi.org/project/zerox-swap-py/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Typed](https://img.shields.io/badge/typing-strict-blue.svg)](https://docs.python.org/3/library/typing.html)

A modern, fully typed Python client for the [0x Swap API v2](https://0x.org/docs) —
the 0x DEX aggregator that sources liquidity across on-chain exchanges and
returns ready-to-sign swap transactions.

- Sync (`ZeroExClient`) and async (`AsyncZeroExClient`) clients backed by `httpx`.
- Both routing flavours: **Permit2** (gasless approvals via EIP-712 signature) and
  **AllowanceHolder** (classic ERC-20 allowance).
- `price` (indicative) and `quote` (firm, with calldata) for each flavour.
- Pydantic v2 response models with full field documentation, tolerant of the
  API's evolving payload (`extra="allow"`).
- Multi-chain via `chainId`; discover supported chains with `get_chains()`.
- Automatic retry with exponential backoff on HTTP 429 (honours `Retry-After`).
- `py.typed` — ships type information for downstream `mypy` users.

## Installation

```bash
pip install zerox-swap-py
```

To build and sign transactions locally, install the optional `exec` extra,
which pulls in `web3`:

```bash
pip install "zerox-swap-py[exec]"
```

## Authentication

Every request to the 0x API requires **two** headers:

- `0x-api-key` — your API key from [dashboard.0x.org](https://dashboard.0x.org).
- `0x-version: v2` — the API version. This client always sends it for you.

Without a valid key the API responds `401 Unauthorized`.

## Quickstart

```python
from zerox_swap import ZeroExClient, SwapParams

WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"

with ZeroExClient(api_key="YOUR_KEY") as client:
    params = SwapParams(
        chain_id=1,                       # Ethereum mainnet
        sell_token=WETH,
        buy_token=USDC,
        sell_amount="1000000000000000000",  # 1 WETH, in wei
        taker="0x47E2D28169738039755586743E2dfCF3bd643f86",
    )

    # Indicative price (no transaction calldata):
    price = client.get_price(params)
    print(price.buy_amount, price.liquidity_available)

    # Firm quote (includes signable transaction calldata):
    quote = client.get_quote(params)
    if quote.transaction is not None:
        print(quote.transaction.to, quote.transaction.data)
```

### Permit2 vs AllowanceHolder

By default the client uses the **Permit2** endpoints. To use the classic
**AllowanceHolder** flow instead, pass `routing="allowance-holder"`:

```python
quote = client.get_quote(params, routing="allowance-holder")
# AllowanceHolder responses omit the `permit2` object; approve `allowance_target`.
```

### Async

```python
import asyncio
from zerox_swap import AsyncZeroExClient, SwapParams

async def main() -> None:
    async with AsyncZeroExClient(api_key="YOUR_KEY") as client:
        chains = await client.get_chains()
        print([c.chain_id for c in chains.chains])

asyncio.run(main())
```

## Supported endpoints

| Method | HTTP | Endpoint |
| --- | --- | --- |
| `get_price(params)` | `GET` | `/swap/permit2/price` |
| `get_quote(params)` | `GET` | `/swap/permit2/quote` |
| `get_price(params, routing="allowance-holder")` | `GET` | `/swap/allowance-holder/price` |
| `get_quote(params, routing="allowance-holder")` | `GET` | `/swap/allowance-holder/quote` |
| `get_chains()` | `GET` | `/swap/chains` |

## Error handling

All errors derive from `ZeroExError`:

```python
from zerox_swap import ZeroExError, ZeroExAPIError, ZeroExRateLimitError

try:
    quote = client.get_quote(params)
except ZeroExRateLimitError as exc:
    ...  # 429 after retries; inspect exc.retry_after
except ZeroExAPIError as exc:
    ...  # any other non-2xx; inspect exc.status_code / exc.body
except ZeroExError:
    ...  # any other library error
```

## Development

```bash
pip install -e ".[dev]"
ruff check .
mypy
pytest -q
```

Live integration tests are deselected by default. To run them you must export a
real API key:

```bash
export ZEROX_API_KEY=your_key
pytest -m integration
```

## License

[MIT](LICENSE) © Robert Ruben
