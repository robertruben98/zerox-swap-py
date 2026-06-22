"""Tests for the shared configuration and HTTP plumbing."""

from __future__ import annotations

from datetime import datetime, timezone

from zerox_swap._base import (
    API_VERSION,
    DEFAULT_API_KEY_HEADER,
    DEFAULT_BASE_URL,
    DEFAULT_VERSION_HEADER,
    ZeroExConfig,
    backoff_delay,
    parse_retry_after,
)


def test_default_base_url() -> None:
    assert DEFAULT_BASE_URL == "https://api.0x.org"


def test_version_header_always_sent_even_without_api_key() -> None:
    headers = ZeroExConfig().headers()
    assert headers[DEFAULT_VERSION_HEADER] == API_VERSION
    assert API_VERSION == "v2"
    # No api key configured -> no api-key header, but version is still present.
    assert DEFAULT_API_KEY_HEADER not in headers


def test_api_key_added_when_set_alongside_version() -> None:
    headers = ZeroExConfig(api_key="secret").headers()
    assert headers[DEFAULT_API_KEY_HEADER] == "secret"
    assert headers[DEFAULT_VERSION_HEADER] == "v2"


def test_api_key_header_name_is_overridable() -> None:
    headers = ZeroExConfig(api_key="secret", api_key_header="X-Custom-Key").headers()
    assert headers["X-Custom-Key"] == "secret"


def test_base_url_trailing_slash_stripped() -> None:
    assert ZeroExConfig(base_url="https://proxy.example/").base_url == "https://proxy.example"


def test_url_joins_path() -> None:
    config = ZeroExConfig()
    assert config.url("/swap/permit2/price") == "https://api.0x.org/swap/permit2/price"
    assert config.url("swap/chains") == "https://api.0x.org/swap/chains"


def test_parse_retry_after_seconds() -> None:
    assert parse_retry_after({"Retry-After": "12"}) == 12.0


def test_parse_retry_after_http_date() -> None:
    now = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    delay = parse_retry_after({"Retry-After": "Thu, 01 Jan 2026 00:00:30 GMT"}, now=now)
    assert delay == 30.0


def test_parse_retry_after_absent_is_none() -> None:
    assert parse_retry_after({}) is None


def test_backoff_delay_is_exponential() -> None:
    assert backoff_delay(0.5, 0, None) == 0.5
    assert backoff_delay(0.5, 1, None) == 1.0
    assert backoff_delay(0.5, 2, None) == 2.0


def test_backoff_delay_respects_larger_retry_after() -> None:
    assert backoff_delay(0.5, 0, 10.0) == 10.0
    assert backoff_delay(0.5, 4, 1.0) == 8.0  # computed 8.0 > retry_after 1.0
