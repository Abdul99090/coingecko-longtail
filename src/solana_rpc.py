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
from .http_util import HttpError, RateLimiter, request_json

TTL_SUPPLY = 600
TTL_ACCOUNT = 900
TTL_LARGEST = 1800


class SolanaRpcError(Exception):
    pass


class SolanaRPC:
    def __init__(self, url: str | None = None):
        # Configured URL first, then public fallbacks: a single blocked or
        # rate-limited host must not blank the authority check.
        self.urls = [url] if url else list(config.SOLANA_RPC_URLS)
        self.url = self.urls[0]
        self._limiter = RateLimiter(0.4)
        self._heavy_limiter = RateLimiter(3.0)  # getTokenLargestAccounts
        self._id = 0
        self._dead: set[str] = set()  # endpoints that already failed this run

    def _post(self, payload: dict, limiter: RateLimiter):
        last_exc: Exception | None = None
        for url in self.urls:
            if url in self._dead:
                continue
            try:
                resp = request_json("POST", url, payload=payload,
                                    limiter=limiter, max_retries=1)
            except HttpError as exc:
                last_exc = exc
                self._dead.add(url)  # don't re-pay its timeout every call
                continue
            self.url = url  # stick with the endpoint that answered
            return resp
        raise last_exc if last_exc else SolanaRpcError(
            "all Solana RPC endpoints unreachable this run")

    def _call(self, method: str, params: list, ttl: float, heavy: bool = False):
        cache_key = f"solrpc:{method}:{params}"
        hit = cache.get_entry(cache_key, ttl)
        if hit is not None:
            return hit["data"], hit["fetched_at"]
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        limiter = self._heavy_limiter if heavy else self._limiter
        resp = self._post(payload, limiter)
        if "error" in resp:
            raise SolanaRpcError(f"{method}: {resp['error']}")
        result = resp.get("result")
        fetched_at = cache.put(cache_key, result)
        return result, fetched_at

    def get_health(self) -> str:
        resp = self._post({"jsonrpc": "2.0", "id": 1,
                           "method": "getHealth", "params": []}, self._limiter)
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
