"""zerox-swap-py: a modern Python client for the 0x Swap API v2."""

from __future__ import annotations

from .async_client import AsyncZeroExClient
from .client import ZeroExClient
from .exceptions import ZeroExAPIError, ZeroExError, ZeroExRateLimitError
from .models import (
    Chain,
    ChainsResponse,
    Eip712,
    Fee,
    Fees,
    Fill,
    Issues,
    Permit2,
    Route,
    SwapParams,
    SwapResponse,
    TokenMetadata,
    Transaction,
)

__version__ = "0.1.0"

__all__ = [
    "ZeroExClient",
    "AsyncZeroExClient",
    "ZeroExError",
    "ZeroExAPIError",
    "ZeroExRateLimitError",
    "SwapParams",
    "SwapResponse",
    "Fees",
    "Fee",
    "Issues",
    "Permit2",
    "Eip712",
    "Route",
    "Fill",
    "TokenMetadata",
    "Transaction",
    "Chain",
    "ChainsResponse",
]
