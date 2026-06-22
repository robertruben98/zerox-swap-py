"""Endpoint path resolution shared by the sync and async clients."""

from __future__ import annotations

from typing import Dict, Literal, Tuple

# Routing flavour and request kind, narrowed for callers and type checkers.
Routing = Literal["permit2", "allowance-holder"]
Kind = Literal["price", "quote"]

_PATHS: Dict[Tuple[str, str], str] = {
    ("permit2", "price"): "/swap/permit2/price",
    ("permit2", "quote"): "/swap/permit2/quote",
    ("allowance-holder", "price"): "/swap/allowance-holder/price",
    ("allowance-holder", "quote"): "/swap/allowance-holder/quote",
}


def swap_path(routing: str, kind: str) -> str:
    """Resolve the endpoint path for a routing flavour and request kind.

    Args:
        routing: ``"permit2"`` or ``"allowance-holder"``.
        kind: ``"price"`` or ``"quote"``.

    Returns:
        The endpoint path, e.g. ``"/swap/permit2/quote"``.

    Raises:
        ValueError: If ``routing`` is not a recognised value.
    """
    try:
        return _PATHS[(routing, kind)]
    except KeyError:
        valid = sorted({r for r, _ in _PATHS})
        raise ValueError(f"Unknown routing {routing!r}; expected one of {valid}.") from None
