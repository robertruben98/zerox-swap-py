"""Asynchronous client for the 0x Swap API v2."""

from __future__ import annotations

import asyncio
from types import TracebackType
from typing import Optional

import httpx

from ._base import (
    API_VERSION,
    DEFAULT_API_KEY_HEADER,
    DEFAULT_BACKOFF_BASE,
    DEFAULT_BASE_URL,
    DEFAULT_MAX_RETRIES,
    DEFAULT_TIMEOUT,
    DEFAULT_VERSION_HEADER,
    ZeroExConfig,
    backoff_delay,
    parse_retry_after,
    safe_json,
)
from ._endpoints import Routing, swap_path
from .exceptions import ZeroExAPIError, ZeroExRateLimitError
from .models import ChainsResponse, SwapParams, SwapResponse


class AsyncZeroExClient:
    """Async counterpart of :class:`~zerox_swap.client.ZeroExClient`.

    Same configuration and behaviour, backed by ``httpx.AsyncClient``. Every
    request carries the required ``0x-version: v2`` header.

    Use it as an async context manager so the connection pool is closed::

        async with AsyncZeroExClient(api_key="...") as client:
            quote = await client.get_quote(params)
    """

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        api_key_header: str = DEFAULT_API_KEY_HEADER,
        version_header: str = DEFAULT_VERSION_HEADER,
        api_version: str = API_VERSION,
        max_retries: int = DEFAULT_MAX_RETRIES,
        backoff_base: float = DEFAULT_BACKOFF_BASE,
        timeout: float = DEFAULT_TIMEOUT,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        """Create an async client.

        Args:
            api_key: Your 0x API key (from dashboard.0x.org). Required by the
                live API; the constructor allows ``None`` only for testing.
            base_url: Base URL of the 0x API. Override to target a proxy.
            api_key_header: Header name the ``api_key`` is sent under. Defaults
                to ``0x-api-key``.
            version_header: Header name for the API version. Defaults to
                ``0x-version``.
            api_version: API version value, always sent. Defaults to ``v2``.
            max_retries: Maximum number of automatic retries on HTTP 429.
            backoff_base: Base delay (seconds) for exponential backoff between
                429 retries.
            timeout: Per-request timeout in seconds.
            transport: Optional custom ``httpx`` async transport, primarily for
                testing (e.g. a ``MockTransport``).
        """
        self._config = ZeroExConfig(
            base_url=base_url,
            api_key=api_key,
            api_key_header=api_key_header,
            version_header=version_header,
            api_version=api_version,
            max_retries=max_retries,
            backoff_base=backoff_base,
            timeout=timeout,
        )
        self._client = httpx.AsyncClient(
            timeout=timeout,
            headers=self._config.headers(),
            transport=transport,
        )

    @property
    def base_url(self) -> str:
        return self._config.base_url

    # -- lifecycle ---------------------------------------------------------

    async def aclose(self) -> None:
        """Close the underlying async HTTP connection pool.

        Safe to await multiple times. Called automatically when the client is
        used as an async context manager.
        """
        await self._client.aclose()

    async def __aenter__(self) -> AsyncZeroExClient:
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        await self.aclose()

    # -- low-level request with retry/backoff ------------------------------

    async def _get(self, path: str, *, params: Optional[dict[str, str]] = None) -> object:
        url = self._config.url(path)
        attempt = 0
        while True:
            response = await self._client.get(url, params=params)
            if response.status_code < 400:
                return safe_json(response)

            if response.status_code == 429 and attempt < self._config.max_retries:
                retry_after = parse_retry_after(response.headers)
                delay = backoff_delay(self._config.backoff_base, attempt, retry_after)
                if delay > 0:
                    await asyncio.sleep(delay)
                attempt += 1
                continue

            body = safe_json(response)
            message = f"GET {url} failed with status {response.status_code}"
            if response.status_code == 429:
                raise ZeroExRateLimitError(
                    message,
                    status_code=429,
                    body=body,
                    retry_after=parse_retry_after(response.headers),
                )
            raise ZeroExAPIError(message, status_code=response.status_code, body=body)

    # -- swap endpoints ----------------------------------------------------

    async def get_price(self, params: SwapParams, *, routing: Routing = "permit2") -> SwapResponse:
        """Get an indicative price (``GET /swap/{routing}/price``).

        See :meth:`ZeroExClient.get_price <zerox_swap.client.ZeroExClient.get_price>`.

        Args:
            params: The swap to price.
            routing: ``"permit2"`` (default) or ``"allowance-holder"``.

        Returns:
            The parsed price response.

        Raises:
            ValueError: If ``routing`` is not a recognised value.
            ZeroExRateLimitError: If rate limited (HTTP 429) past ``max_retries``.
            ZeroExAPIError: For any other non-success HTTP status.
        """
        data = await self._get(swap_path(routing, "price"), params=params.to_query())
        return SwapResponse.model_validate(data)

    async def get_quote(self, params: SwapParams, *, routing: Routing = "permit2") -> SwapResponse:
        """Get a firm quote (``GET /swap/{routing}/quote``).

        See :meth:`ZeroExClient.get_quote <zerox_swap.client.ZeroExClient.get_quote>`.

        Args:
            params: The swap to quote.
            routing: ``"permit2"`` (default) or ``"allowance-holder"``.

        Returns:
            The parsed quote response, whose ``transaction`` is ready to sign.

        Raises:
            ValueError: If ``routing`` is not a recognised value.
            ZeroExRateLimitError: If rate limited (HTTP 429) past ``max_retries``.
            ZeroExAPIError: For any other non-success HTTP status.
        """
        data = await self._get(swap_path(routing, "quote"), params=params.to_query())
        return SwapResponse.model_validate(data)

    async def get_chains(self) -> ChainsResponse:
        """List the chains supported by the Swap API (``GET /swap/chains``).

        Returns:
            The parsed chains response.

        Raises:
            ZeroExRateLimitError: If rate limited (HTTP 429) past ``max_retries``.
            ZeroExAPIError: For any other non-success HTTP status.
        """
        data = await self._get("/swap/chains")
        return ChainsResponse.model_validate(data)
