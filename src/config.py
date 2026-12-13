"""Configuration loading.

The CoinGecko API key is read from the environment or from a local `.env`
file in the project root. The key is never printed, logged, or written
anywhere else.
"""

from __future__ import annotations

import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_dotenv(path: str) -> dict:
    values = {}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                values[key.strip()] = value.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return values


_DOTENV = _load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


def get_setting(name: str, default: str | None = None) -> str | None:
    """Environment variable wins over .env, which wins over the default."""
    if name in os.environ:
        return os.environ[name]
    if name in _DOTENV:
        return _DOTENV[name]
    return default


def coingecko_api_key() -> str | None:
    key = get_setting("COINGECKO_API_KEY")
    if not key or key == "your_coingecko_api_key_here":
        return None
    return key


PRO_BASE = get_setting("COINGECKO_PRO_BASE", "https://pro-api.coingecko.com/api/v3")
PUBLIC_BASE = get_setting("COINGECKO_PUBLIC_BASE", "https://api.coingecko.com/api/v3")
SOLANA_RPC_URL = get_setting("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")

# Public fallbacks, tried in order when the primary endpoint is unreachable
# (some networks/proxies block individual RPC hosts). Override the whole
# list with SOLANA_RPC_URLS="https://a,https://b".
_DEFAULT_RPC_URLS = [
    "https://api.mainnet-beta.solana.com",
    "https://solana-rpc.publicnode.com",
    "https://solana.drpc.org",
    "https://rpc.ankr.com/solana",
]
SOLANA_RPC_URLS = [
    u.strip() for u in get_setting(
        "SOLANA_RPC_URLS", ",".join([SOLANA_RPC_URL] + _DEFAULT_RPC_URLS)
    ).split(",") if u.strip()
]
# De-duplicate, keep order (configured URL stays first).
SOLANA_RPC_URLS = list(dict.fromkeys(SOLANA_RPC_URLS))
