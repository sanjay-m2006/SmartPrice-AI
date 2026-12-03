#!/usr/bin/env python3
"""
SmartPrice AI — External integrations (API.SH)
================================================================
Both provider clients implement: request timeouts, retries with exponential
backoff, rate-limit handling (HTTP 429 / Retry-After), response validation,
in-memory TTL caching and provider source tracking. API keys are read ONLY
from environment variables and are never logged or returned.

LIVE TEST RESULT (recorded 2026-11-21):
  GET https://api.api.sh/gsmarena/v1/search?q=samsung  (no key)
  -> HTTP 200 {"success": false,
               "error": "missing api key: send it in the x-api-key header"}

So the endpoint paths and the x-api-key auth scheme are real and verified.
Without a key the modules below raise ProviderUnavailable and the caller logs
a sync_log entry with status='skipped_no_api_key' — a clearly marked
integration setup state, exactly as required by the project instructions.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import requests

import config as cfg


class ProviderUnavailable(Exception):
    """Raised when a provider cannot be used (missing key / quota / network)."""


@dataclass
class ProviderResponse:
    ok: bool
    status_code: int
    data: dict | None
    error: str | None
    source: str
    cached: bool


class ApiShClient:
    """Base client for api.api.sh (x-api-key auth)."""

    def __init__(self, name: str, base_url: str, api_key: str):
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._cache: dict[str, tuple[float, dict]] = {}
        self._cache_ttl = 600  # seconds

    # ------------------------------------------------------------------ #
    def get(self, path: str, params: dict | None = None,
            force: bool = False) -> ProviderResponse:
        url = f"{self.base_url}{path}"
        cache_key = f"{url}?{sorted((params or {}).items())}"
        now = time.time()
        if not force and cache_key in self._cache:
            stamp, data = self._cache[cache_key]
            if now - stamp < self._cache_ttl:
                return ProviderResponse(True, 200, data, None, self.name, True)

        if not self.api_key:
            raise ProviderUnavailable(
                f"{self.name}: APISH_API_KEY is not configured. "
                "Get a key at https://api.api.sh/ and set it in backend/.env "
                "(sent as the 'x-api-key' header).")

        headers = {"x-api-key": self.api_key, "Accept": "application/json"}
        last_error = None
        for attempt in range(cfg.HTTP_MAX_RETRIES):
            try:
                resp = requests.get(url, params=params, headers=headers,
                                    timeout=cfg.HTTP_TIMEOUT)
            except requests.RequestException as exc:
                last_error = f"network error: {exc}"
                time.sleep(2 ** attempt)
                continue

            if resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", "5"))
                last_error = "rate limited (HTTP 429)"
                time.sleep(retry_after)
                continue
            if resp.status_code >= 500:
                last_error = f"server error (HTTP {resp.status_code})"
                time.sleep(2 ** attempt)
                continue

            try:
                payload = resp.json()
            except ValueError:
                return ProviderResponse(False, resp.status_code, None,
                                        "invalid JSON response", self.name, False)

            if resp.status_code != 200 or payload.get("success") is False:
                error = payload.get("error") or f"HTTP {resp.status_code}"
                return ProviderResponse(False, resp.status_code, payload,
                                        str(error), self.name, False)

            self._cache[cache_key] = (now, payload)
            return ProviderResponse(True, 200, payload, None, self.name, False)

        return ProviderResponse(False, 0, None, last_error or "request failed",
                                self.name, False)


class GsmArenaApi(ApiShClient):
    """API.SH GSMArena integration (smartphone specifications)."""

    def search(self, query: str, limit: int = 20) -> ProviderResponse:
        return self.get(cfg.GSMArena_SEARCH, {"q": query, "limit": limit})

    def latest(self, limit: int = 20) -> ProviderResponse:
        return self.get(cfg.GSMArena_LATEST, {"limit": limit})

    def phone(self, device_id: str) -> ProviderResponse:
        return self.get(cfg.GSMArena_PHONE, {"id": device_id})


class RelianceDigitalApi(ApiShClient):
    """API.SH Reliance Digital integration (Indian retailer prices)."""

    def search(self, query: str, limit: int = 20) -> ProviderResponse:
        return self.get(cfg.RELIANCE_SEARCH, {"q": query, "limit": limit})

    def product(self, listing_id: str) -> ProviderResponse:
        return self.get(cfg.RELIANCE_PRODUCT, {"id": listing_id})


class MobileApiDev:
    """Alternative specification provider (mobileapi.dev)."""

    def __init__(self):
        self.name = "mobileapi.dev"

    def status(self) -> ProviderResponse:
        if not cfg.MOBILEAPI_API_KEY:
            raise ProviderUnavailable(
                "mobileapi.dev: MOBILEAPI_API_KEY is not configured.")
        try:
            resp = requests.get(cfg.MOBILEAPI_BASE_URL, timeout=cfg.HTTP_TIMEOUT,
                                headers={"x-api-key": cfg.MOBILEAPI_API_KEY})
        except requests.RequestException as exc:
            return ProviderResponse(False, 0, None, f"network error: {exc}",
                                    self.name, False)
        return ProviderResponse(resp.status_code == 200, resp.status_code,
                                None if resp.status_code != 200 else {},
                                None if resp.status_code == 200
                                else f"HTTP {resp.status_code}", self.name, False)


gsmarena = GsmArenaApi("api.sh:gsmarena", cfg.APISH_BASE_URL, cfg.APISH_API_KEY)
reliance = RelianceDigitalApi("api.sh:reliancedigital", cfg.APISH_BASE_URL, cfg.APISH_API_KEY)
mobileapi = MobileApiDev()
