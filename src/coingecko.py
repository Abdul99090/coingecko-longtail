"""CoinGecko API client.

Uses the Pro API (https://pro-api.coingecko.com/api/v3, header
`x-cg-pro-api-key`) when a key is configured, and transparently falls back
to the public API for market-data endpoints. On-chain endpoints
(/onchain/...) require a key and raise a clear error without one.

All GETs go through the local file cache with per-endpoint TTLs.
"""

from __future__ import annotations

import urllib.parse

from . import cache, config
from .http_util import HttpError, RateLimiter, request_json

TTL_SEARCH = 3600
TTL_MARKET = 300
TTL_COIN = 900
TTL_ONCHAIN = 900


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key if api_key is not None else config.coingecko_api_key()
        self.has_key = bool(self.api_key)
        # Pro plan allows ~500 RPM; stay far below it. Public API is much
        # tighter, so be extra polite there.
        self._pro_limiter = RateLimiter(0.25)
        self._public_limiter = RateLimiter(4.0)

    # -- plumbing ---------------------------------------------------------
    def _get(self, path: str, params: dict | None, ttl: float, pro: bool):
        base = config.PRO_BASE if pro else config.PUBLIC_BASE
        qs = urllib.parse.urlencode(params or {})
        url = f"{base}{path}" + (f"?{qs}" if qs else "")
        cache_key = f"cg:{'pro' if pro else 'pub'}:{path}?{qs}"
        hit = cache.get_entry(cache_key, ttl)
        if hit is not None:
            return hit["data"], hit["fetched_at"]
        headers = {}
        limiter = self._public_limiter
        if pro:
            if not self.has_key:
                raise HttpError(401, "CoinGecko Pro endpoint requires an API key "
                                     "(set COINGECKO_API_KEY in .env).")
            headers["x-cg-pro-api-key"] = self.api_key
            limiter = self._pro_limiter
        data = request_json("GET", url, headers=headers, limiter=limiter)
        fetched_at = cache.put(cache_key, data)
        return data, fetched_at

    def _get_market(self, path: str, params: dict | None, ttl: float):
        """Market endpoints: prefer Pro when a key exists, else public."""
        if self.has_key:
            return self._get(path, params, ttl, pro=True)
        return self._get(path, params, ttl, pro=False)

    # -- market data ------------------------------------------------------
    def search(self, query: str):
        return self._get_market("/search", {"query": query}, TTL_SEARCH)

    def simple_price(self, coin_ids: list[str], vs: str = "usd"):
        params = {"ids": ",".join(coin_ids), "vs_currencies": vs,
                  "include_24hr_change": "true", "include_market_cap": "true"}
        return self._get_market("/simple/price", params, TTL_MARKET)

    def markets(self, coin_ids: list[str] | None = None, vs: str = "usd",
                category: str | None = None, per_page: int = 50):
        params = {"vs_currency": vs, "price_change_percentage": "24h,7d",
                  "per_page": per_page, "page": 1}
        if coin_ids:
            params["ids"] = ",".join(coin_ids)
        if category:
            params["category"] = category
        return self._get_market("/coins/markets", params, TTL_MARKET)

    def coin(self, coin_id: str):
        params = {"localization": "false", "tickers": "false",
                  "market_data": "true", "community_data": "false",
                  "developer_data": "false"}
        return self._get_market(f"/coins/{coin_id}", params, TTL_COIN)

    # -- on-chain (Pro key required) --------------------------------------
    def onchain_token_multi(self, mint: str):
        """Token attributes for a Solana mint: price, mcap, FDV, supply..."""
        return self._get(f"/onchain/networks/solana/tokens/multi/{mint}",
                         None, TTL_ONCHAIN, pro=True)

    def onchain_token_info(self, mint: str):
        """Extended token info (description, links, GT score when present)."""
        return self._get(f"/onchain/networks/solana/tokens/{mint}/info",
                         None, TTL_ONCHAIN, pro=True)

    def onchain_pools(self, mint: str):
        """DEX pools for the token, best first (as returned by CoinGecko)."""
        return self._get(f"/onchain/networks/solana/tokens/{mint}/pools",
                         None, TTL_ONCHAIN, pro=True)

    def onchain_top_holders(self, mint: str):
        """Top holder distribution for the token."""
        return self._get(f"/onchain/networks/solana/tokens/{mint}/top_holders",
                         None, TTL_ONCHAIN, pro=True)

    def onchain_token_price(self, mints: list[str]):
        params_path = "%2C".join(mints)
        return self._get(f"/onchain/simple/networks/solana/token_price/{params_path}",
                         None, TTL_MARKET, pro=True)


# -- response shaping helpers (pure functions, easy to unit-test) ---------

def first_token_attributes(multi_response: dict) -> dict:
    data = multi_response.get("data") or []
    if not data:
        return {}
    return data[0].get("attributes") or {}


def top_pool(pools_response: dict) -> dict | None:
    """Pick the pool with the highest USD reserves."""
    pools = pools_response.get("data") or []
    best, best_reserve = None, -1.0
    for pool in pools:
        attrs = pool.get("attributes") or {}
        try:
            reserve = float(attrs.get("reserve_in_usd") or 0)
        except (TypeError, ValueError):
            reserve = 0.0
        if reserve > best_reserve:
            best, best_reserve = pool, reserve
    return best


def holder_concentration(top_holders_response: dict) -> dict:
    """Aggregate holder distribution: top-1 / top-10 share and holder count."""
    attrs = (top_holders_response.get("data") or {}).get("attributes") or {}
    holders = attrs.get("holders") or []
    distribution = attrs.get("distribution_percentage") or {}

    def _pct(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    top10 = _pct(distribution.get("top_10"))
    top1 = None
    if holders:
        top1 = _pct(holders[0].get("percentage"))
    if top10 is None and holders:
        total = sum(_pct(h.get("percentage")) or 0.0 for h in holders[:10])
        top10 = total if total > 0 else None
    return {
        "holders_listed": len(holders),
        "top1_pct": top1,
        "top10_pct": top10,
        "holder_count": attrs.get("count"),
    }
