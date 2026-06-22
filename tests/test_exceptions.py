"""Tests for the exception hierarchy."""

from __future__ import annotations

from zerox_swap.exceptions import (
    ZeroExAPIError,
    ZeroExError,
    ZeroExRateLimitError,
)


def test_hierarchy() -> None:
    assert issubclass(ZeroExAPIError, ZeroExError)
    assert issubclass(ZeroExRateLimitError, ZeroExAPIError)


def test_api_error_carries_status_and_body() -> None:
    err = ZeroExAPIError("boom", status_code=400, body={"reason": "bad"})
    assert err.status_code == 400
    assert err.body == {"reason": "bad"}
    assert str(err) == "boom"


def test_rate_limit_error_carries_retry_after() -> None:
    err = ZeroExRateLimitError("slow down", status_code=429, body=None, retry_after=5.0)
    assert err.status_code == 429
    assert err.retry_after == 5.0
    # A rate-limit error is also an API error and a library error.
    assert isinstance(err, ZeroExAPIError)
    assert isinstance(err, ZeroExError)
