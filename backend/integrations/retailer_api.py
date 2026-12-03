"""Reliance Digital price provider (API.SH) — see api_clients.py for the
shared client implementation (timeouts, retries, caching, auth handling)."""
from api_clients import RelianceDigitalApi, ProviderUnavailable  # noqa: F401
import config as cfg

reliance = RelianceDigitalApi("api.sh:reliancedigital", cfg.APISH_BASE_URL, cfg.APISH_API_KEY)
