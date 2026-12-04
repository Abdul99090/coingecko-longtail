"""Solana JSON-RPC client (public mainnet-beta endpoint by default).

Used to cross-check CoinGecko data directly on-chain:
- getTokenSupply            -> total supply + decimals
- getAccountInfo (parsed)   -> mint authority / freeze authority of the mint
- getTokenLargestAccounts   -> largest token accounts (heavy method: the
                               public RPC rate-limits it, so it is throttled
                               harder and cached longer)
"""

from __future__ import annotations

from . import cache, config
from .http_util import RateLimiter, request_json

TTL_SUPPLY = 600
TTL_ACCOUNT = 900
TTL_LARGEST = 1800


class SolanaRpcError(Exception):
    pass


class SolanaRPC:
    def __init__(self, url: str | None = None):
        self.url = url or config.SOLANA_RPC_URL
        self._limiter = RateLimiter(0.4)
        self._heavy_limiter = RateLimiter(3.0)  # getTokenLargestAccounts
        self._id = 0

    def _call(self, method: str, params: list, ttl: float, heavy: bool = False):
        cache_key = f"solrpc:{method}:{params}"
        hit = cache.get_entry(cache_key, ttl)
        if hit is not None:
            return hit["data"], hit["fetched_at"]
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        limiter = self._heavy_limiter if heavy else self._limiter
        resp = request_json("POST", self.url, payload=payload, limiter=limiter)
        if "error" in resp:
            raise SolanaRpcError(f"{method}: {resp['error']}")
        result = resp.get("result")
        fetched_at = cache.put(cache_key, result)
        return result, fetched_at

    def get_health(self) -> str:
        resp = request_json("POST", self.url, limiter=self._limiter, payload={
            "jsonrpc": "2.0", "id": 1, "method": "getHealth", "params": []})
        return resp.get("result", "unknown")

    def get_token_supply(self, mint: str):
        result, fetched_at = self._call("getTokenSupply", [mint], TTL_SUPPLY)
        return (result or {}).get("value") or {}, fetched_at

    def get_mint_info(self, mint: str):
        """Parsed mint account: supply, decimals, mint/freeze authority."""
        params = [mint, {"encoding": "jsonParsed"}]
        result, fetched_at = self._call("getAccountInfo", params, TTL_ACCOUNT)
        value = (result or {}).get("value") or {}
        parsed = ((value.get("data") or {}).get("parsed") or {}).get("info") or {}
        return {
            "mint_authority": parsed.get("mintAuthority"),
            "freeze_authority": parsed.get("freezeAuthority"),
            "supply_raw": parsed.get("supply"),
            "decimals": parsed.get("decimals"),
            "is_initialized": parsed.get("isInitialized"),
            "owner_program": value.get("owner"),
        }, fetched_at

    def get_largest_accounts(self, mint: str):
        result, fetched_at = self._call(
            "getTokenLargestAccounts", [mint], TTL_LARGEST, heavy=True)
        return (result or {}).get("value") or [], fetched_at


def largest_accounts_summary(accounts: list, total_supply_ui: float | None) -> dict:
    """Share held by the largest token accounts (top-1 / top-10 / total)."""
    amounts = []
    for acc in accounts:
        ui = acc.get("uiAmount")
        if ui is None:
            try:
                ui = float(acc.get("amount", 0)) / (10 ** int(acc.get("decimals", 0)))
            except (TypeError, ValueError):
                ui = 0.0
        amounts.append(float(ui or 0))
    summary = {"accounts_listed": len(amounts)}
    if total_supply_ui and total_supply_ui > 0:
        summary["top1_pct"] = amounts[0] / total_supply_ui * 100 if amounts else None
        summary["top10_pct"] = sum(amounts[:10]) / total_supply_ui * 100
        summary["listed_pct"] = sum(amounts) / total_supply_ui * 100
    return summary
