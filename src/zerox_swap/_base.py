"""Shared configuration and HTTP plumbing for the sync and async clients."""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Dict, Mapping, Optional

import httpx

DEFAULT_BASE_URL = "https://api.0x.org"
DEFAULT_API_KEY_HEADER = "0x-api-key"
DEFAULT_VERSION_HEADER = "0x-version"
API_VERSION = "v2"
DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_BASE = 0.5
DEFAULT_TIMEOUT = 30.0


class ZeroExConfig:
    """Holds connection settings shared by both client flavours.

    The 0x API requires the ``0x-version`` header on every request; this config
    always emits it (value :data:`API_VERSION`, ``"v2"``) regardless of whether
    an API key is set, because forgetting it is a common integration mistake.
    """

    def __init__(
        self,
        *,
        base_url: str = DEFAULT_BASE_URL,
        api_key: Optional[str] = None,
        api_key_header: str = DEFAULT_API_KEY_HEADER,
        version_header: str = DEFAULT_VERSION_HEADER,
        api_version: str = API_VERSION,
        max_retries: int = DEFAULT_MAX_RETRIES,
        backoff_base: float = DEFAULT_BACKOFF_BASE,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.api_key_header = api_key_header
        self.version_header = version_header
        self.api_version = api_version
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.timeout = timeout

    def headers(self) -> Dict[str, str]:
        """Build default request headers.

        Always includes ``Accept: application/json`` and the ``0x-version``
        header. The API-key header is added only when an ``api_key`` is
        configured.
        """
        headers = {
            "Accept": "application/json",
            self.version_header: self.api_version,
        }
        if self.api_key:
            headers[self.api_key_header] = self.api_key
        return headers

    def url(self, path: str) -> str:
        """Join ``path`` onto the configured base URL."""
        return f"{self.base_url}/{path.lstrip('/')}"


def parse_retry_after(
    headers: Mapping[str, str], *, now: Optional[datetime] = None
) -> Optional[float]:
    """Extract the ``Retry-After`` delay in seconds, if present.

    Per RFC 7231 the header may be either a number of seconds (delta) or an
    HTTP-date. Both forms are supported; an HTTP-date is converted to a delay
    relative to ``now`` (defaulting to the current UTC time) and clamped to a
    non-negative value. Returns ``None`` when the header is absent or
    unparseable, so callers fall back to exponential backoff.
    """
    value = headers.get("Retry-After") or headers.get("retry-after")
    if value is None:
        return None

    text = str(value).strip()

    # Form 1: a number of seconds.
    try:
        return float(text)
    except ValueError:
        pass

    # Form 2: an HTTP-date.
    try:
        target = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if target is None:
        return None
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)

    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)

    delay = (target - current).total_seconds()
    return max(0.0, delay)


def backoff_delay(base: float, attempt: int, retry_after: Optional[float]) -> float:
    """Compute the wait before the next retry (exponential, server-hint aware).

    ``attempt`` is zero-based. A server-provided ``Retry-After`` wins when it is
    larger than the computed exponential backoff.
    """
    computed = base * float(2**attempt)
    if retry_after is not None:
        return max(computed, retry_after)
    return computed


def safe_json(response: httpx.Response) -> object:
    """Return parsed JSON, or the raw text if the body is not valid JSON."""
    try:
        return response.json()
    except ValueError:
        return response.text
