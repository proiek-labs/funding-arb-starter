"""Typed read-only HTTP client for Proiek Quant API (quant.i4bc.com)."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx


class ProiekApiError(RuntimeError):
    """Raised when Proiek Quant API returns a non-2xx response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code


class ProiekQuantClient:
    """Strictly read-only client for quant.i4bc.com/v1/* endpoints."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 12.0,
        max_retries_429: int = 2,
    ) -> None:
        self.api_key = (api_key or os.getenv("PROIEK_API_KEY", "")).strip()
        self.base_url = (
            base_url or os.getenv("PROIEK_API_URL", "https://quant.i4bc.com")
        ).rstrip("/")
        self.max_retries_429 = max(0, max_retries_429)
        self.last_rate_limit_headers: dict[str, str] = {}
        self._client = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={"User-Agent": "proiek-funding-arb-starter/0.1.0"},
        )

    def __enter__(self) -> "ProiekQuantClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        authenticated: bool = True,
    ) -> dict[str, Any]:
        headers: dict[str, str] = {}
        if authenticated:
            if not self.api_key:
                raise ValueError(
                    "PROIEK_API_KEY is required. Get a key at https://quant.i4bc.com/#pricing"
                )
            headers["X-API-Key"] = self.api_key

        clean_params = {k: v for k, v in (params or {}).items() if v is not None}

        for attempt in range(self.max_retries_429 + 1):
            resp = self._client.get(path, params=clean_params, headers=headers)
            self.last_rate_limit_headers = {
                k: v
                for k, v in resp.headers.items()
                if k.lower().startswith(("x-ratelimit-", "x-proiek-"))
            }
            if resp.status_code == 429 and attempt < self.max_retries_429:
                retry_after = float(resp.headers.get("Retry-After", "2"))
                time.sleep(min(retry_after, 10.0))
                continue
            if resp.status_code >= 400:
                raise ProiekApiError(resp.status_code, resp.text[:240])
            return resp.json()

        raise ProiekApiError(429, "Rate limit exceeded after retries")

    def get_health(self) -> dict[str, Any]:
        return self._request("/v1/health", authenticated=False)

    def get_live(
        self,
        symbol: str | None = None,
        venue: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        return self._request(
            "/v1/live",
            params={"symbol": symbol, "venue": venue, "limit": limit},
        )

    def get_spreads(
        self,
        symbol: str | None = None,
        long_venue: str | None = None,
        short_venue: str | None = None,
        slug: str | None = None,
        min_net_apr: float | None = None,
        executable_10k: bool | None = None,
        executable_50k: bool | None = None,
        limit: int = 25,
    ) -> dict[str, Any]:
        return self._request(
            "/v1/spreads",
            params={
                "symbol": symbol,
                "long_venue": long_venue,
                "short_venue": short_venue,
                "slug": slug,
                "min_net_apr": min_net_apr,
                "executable_10k": "true" if executable_10k else None,
                "executable_50k": "true" if executable_50k else None,
                "limit": limit,
            },
        )

    def get_history(
        self,
        slug: str | None = None,
        symbol: str | None = None,
        venue: str | None = None,
        hours: int = 24,
        limit: int = 240,
    ) -> dict[str, Any]:
        if not slug and not symbol:
            raise ValueError("Provide either 'slug' or 'symbol'")
        return self._request(
            "/v1/history",
            params={
                "slug": slug,
                "symbol": symbol,
                "venue": venue,
                "hours": hours,
                "limit": limit,
            },
        )
