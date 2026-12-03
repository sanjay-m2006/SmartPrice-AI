"""GSMArena specification provider (API.SH) — see api_clients.py for the
shared client implementation (timeouts, retries, caching, auth handling)."""
from api_clients import GsmArenaApi, ProviderUnavailable  # noqa: F401
import config as cfg

gsmarena = GsmArenaApi("api.sh:gsmarena", cfg.APISH_BASE_URL, cfg.APISH_API_KEY)
