"""Command-line entry point.

Usage:
    python -m src.cli <solana-mint-address>
    python -m src.cli <ticker-or-name>          (resolved via CoinGecko search)

Produces a due-diligence memo on stdout and saves it under reports/.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import re
import sys

from . import config, memo as memo_mod, scoring
from .coingecko import (CoinGeckoClient, first_token_attributes,
                        holder_concentration, top_pool)
from .http_util import HttpError
from .solana_rpc import SolanaRPC, SolanaRpcError, largest_accounts_summary

BASE58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def _is_mint(text: str) -> bool:
    return bool(BASE58.match(text.strip()))


def _f(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def resolve(client: CoinGeckoClient, query: str):
    """Return (mint, coin_id, search_hit_name). Either may be None."""
    query = query.strip()
    if _is_mint(query):
        return query, None, None
    data, _ = client.search(query)
    coins = data.get("coins") or []
    if not coins:
        raise SystemExit(f"No CoinGecko match for '{query}'.")
    hit = coins[0]
    coin_id = hit.get("id")
    mint = None
    if coin_id:
        try:
            detail, _ = client.coin(coin_id)
            mint = ((detail.get("platforms") or {}).get("solana")) or None
        except HttpError:
            mint = None
    return mint, coin_id, hit.get("name")


def gather(client: CoinGeckoClient, rpc: SolanaRPC, mint: str | None,
           coin_id: str | None) -> dict:
    sources, gaps = [], []
    market: dict = {}
    onchain: dict = {}
    rpc_data: dict = {}

    # ---- CoinGecko on-chain token data first: it can reveal the coin id --
    if mint and client.has_key:
        try:
            multi, fetched = client.onchain_token_multi(mint)
            sources.append({"label": "CoinGecko on-chain token",
                            "endpoint": f"/onchain/networks/solana/tokens/multi/{mint}",
                            "fetched_at": fetched})
            attrs = first_token_attributes(multi)
            decimals = attrs.get("decimals")
            raw_supply = _f(attrs.get("total_supply"))
            supply_ui = None
            if raw_supply is not None and isinstance(decimals, int):
                # CoinGecko on-chain reports supply in raw base units.
                supply_ui = raw_supply / (10 ** decimals)
            onchain.update({
                "name": attrs.get("name"),
                "symbol": (attrs.get("symbol") or "").upper() or None,
                "total_supply_ui": supply_ui,
                "price_usd": _f(attrs.get("price_usd")),
            })
            if not coin_id and attrs.get("coingecko_coin_id"):
                coin_id = attrs["coingecko_coin_id"]
            onchain["_attrs"] = attrs
        except HttpError as exc:
            gaps.append(f"CoinGecko on-chain token data failed: {exc}")

    # ---- CoinGecko market data ------------------------------------------
    if coin_id:
        try:
            rows, fetched = client.markets([coin_id])
            sources.append({"label": "CoinGecko markets",
                            "endpoint": f"/coins/markets?ids={coin_id}",
                            "fetched_at": fetched})
            if rows:
                row = rows[0]
                market = {
                    "name": row.get("name"), "symbol": (row.get("symbol") or "").upper(),
                    "price_usd": _f(row.get("current_price")),
                    "market_cap_usd": _f(row.get("market_cap")),
                    "market_cap_rank": row.get("market_cap_rank"),
                    "fdv_usd": _f(row.get("fully_diluted_valuation")),
                    "volume_24h_usd": _f(row.get("total_volume")),
                    "change_24h_pct": _f(row.get("price_change_percentage_24h")),
                    "change_7d_pct": _f(row.get("price_change_percentage_7d_in_currency")),
                    "ath_change_pct": _f(row.get("ath_change_percentage")),
                }
        except HttpError as exc:
            gaps.append(f"CoinGecko market data failed: {exc}")
    else:
        gaps.append("CoinGecko coin id unresolved — market snapshot limited to on-chain data.")

    # Fallback market snapshot from on-chain attributes if /coins/markets
    # did not produce one.
    if not market and onchain.get("_attrs"):
        attrs = onchain["_attrs"]
        changes = attrs.get("price_change_percentage") or {}
        market = {
            "name": attrs.get("name"), "symbol": onchain.get("symbol"),
            "price_usd": onchain.get("price_usd"),
            "market_cap_usd": _f(attrs.get("market_cap_usd")),
            "fdv_usd": _f(attrs.get("fdv_usd")),
            "volume_24h_usd": _f((attrs.get("volume_usd") or {}).get("h24")),
            "change_24h_pct": _f(changes.get("h24")),
            "change_7d_pct": None, "ath_change_pct": None,
            "market_cap_rank": None,
        }

    # ---- CoinGecko on-chain pools + holders ------------------------------
    if mint and client.has_key:
        try:
            pools_resp, fetched = client.onchain_pools(mint)
            sources.append({"label": "CoinGecko on-chain pools",
                            "endpoint": f"/onchain/networks/solana/tokens/{mint}/pools",
                            "fetched_at": fetched})
            best = top_pool(pools_resp)
            pools = pools_resp.get("data") or []
            if best:
                attrs = best.get("attributes") or {}
                rels = (best.get("relationships") or {}).get("dex") or {}
                onchain["top_pool"] = {
                    "name": attrs.get("name"),
                    "dex": ((rels.get("data") or {}).get("id") or "").replace("solana_", ""),
                    "reserve_usd": _f(attrs.get("reserve_in_usd")),
                    "volume_24h_usd": _f((attrs.get("volume_usd") or {}).get("h24")),
                }
            onchain["pool_count"] = len(pools)
        except HttpError as exc:
            gaps.append(f"CoinGecko pool data failed: {exc}")

        try:
            holders_resp, fetched = client.onchain_top_holders(mint)
            sources.append({"label": "CoinGecko top holders",
                            "endpoint": f"/onchain/networks/solana/tokens/{mint}/top_holders",
                            "fetched_at": fetched})
            onchain["concentration"] = holder_concentration(holders_resp)
        except HttpError as exc:
            gaps.append(f"CoinGecko top-holders data failed: {exc}")
    elif mint:
        gaps.append("No CoinGecko API key configured — on-chain endpoints skipped "
                    "(set COINGECKO_API_KEY in .env).")

    # ---- Solana RPC cross-checks -----------------------------------------
    supply_ui = None
    if mint:
        try:
            supply, fetched = rpc.get_token_supply(mint)
            sources.append({"label": "Solana RPC token supply",
                            "endpoint": "getTokenSupply", "fetched_at": fetched})
            rpc_data["supply"] = supply
            supply_ui = _f(supply.get("uiAmount"))
        except (SolanaRpcError, HttpError) as exc:
            gaps.append(f"Solana RPC getTokenSupply failed: {exc}")
        try:
            mint_info, fetched = rpc.get_mint_info(mint)
            sources.append({"label": "Solana RPC mint account",
                            "endpoint": "getAccountInfo (jsonParsed)", "fetched_at": fetched})
            rpc_data["mint_info"] = mint_info
        except (SolanaRpcError, HttpError) as exc:
            gaps.append(f"Solana RPC getAccountInfo failed: {exc}")
        try:
            largest, fetched = rpc.get_largest_accounts(mint)
            sources.append({"label": "Solana RPC largest accounts",
                            "endpoint": "getTokenLargestAccounts", "fetched_at": fetched})
            rpc_data["largest_summary"] = largest_accounts_summary(largest, supply_ui)
        except (SolanaRpcError, HttpError) as exc:
            gaps.append(f"Solana RPC getTokenLargestAccounts unavailable this run "
                        f"(public RPC rate-limits this method): {exc}")
    else:
        gaps.append("No Solana mint address resolved — on-chain checks skipped.")

    onchain.pop("_attrs", None)
    return {"mint": mint, "coin_id": coin_id, "market": market,
            "onchain": onchain, "rpc": rpc_data, "sources": sources, "gaps": gaps}


def score_report(report: dict) -> dict:
    market, onchain, rpc_data = report["market"], report["onchain"], report["rpc"]
    pool = onchain.get("top_pool") or {}
    conc = onchain.get("concentration") or {}
    cross = rpc_data.get("largest_summary") or {}
    mint_info = rpc_data.get("mint_info") or {}

    # Prefer CoinGecko's holder distribution; fall back to RPC largest accounts.
    top10 = conc.get("top10_pct")
    top1 = conc.get("top1_pct")
    if top10 is None and cross.get("top10_pct") is not None:
        top10, top1 = cross["top10_pct"], cross.get("top1_pct")

    age_days = None
    scores = {
        "liquidity": scoring.liquidity_score(pool.get("reserve_usd"),
                                             pool.get("volume_24h_usd") or market.get("volume_24h_usd")),
        "holder_concentration": scoring.concentration_score(top10, top1),
        "authority": scoring.authority_score(
            mint_info.get("mint_authority"), mint_info.get("freeze_authority"),
            known=bool(mint_info) and mint_info.get("is_initialized") is not None),
        "volatility": scoring.volatility_score(market.get("change_24h_pct"),
                                               market.get("change_7d_pct"),
                                               market.get("ath_change_pct")),
        "maturity": scoring.maturity_score(market.get("market_cap_usd"), age_days),
    }
    values = {k: v[0] for k, v in scores.items()}
    overall, band = scoring.overall_score(values)
    report["scores"] = scores
    report["overall"] = overall
    report["band"] = band
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.cli",
        description="Solana token due-diligence agent (CoinGecko + Solana RPC).")
    parser.add_argument("query", help="Solana mint address, or a ticker/name to resolve via CoinGecko search")
    parser.add_argument("--out-dir", default=os.path.join(config.PROJECT_ROOT, "reports"),
                        help="Directory for the saved memo (default: reports/)")
    args = parser.parse_args(argv)

    client = CoinGeckoClient()
    rpc = SolanaRPC()
    mint, coin_id, _hit = resolve(client, args.query)
    if mint is None and coin_id is None:
        print("Could not resolve a Solana token from that input.", file=sys.stderr)
        return 2

    report = gather(client, rpc, mint, coin_id)
    report = score_report(report)
    text = memo_mod.render(report)
    print(text)

    symbol = (report["market"].get("symbol") or report["onchain"].get("symbol") or "token")
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M")
    os.makedirs(args.out_dir, exist_ok=True)
    out_path = os.path.join(args.out_dir, f"{symbol}-{stamp}.md")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"[memo saved to {out_path}]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
