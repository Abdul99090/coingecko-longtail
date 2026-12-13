"""Watchlist monitor mode.

Usage:
    python -m src.monitor bonk JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN
    python -m src.monitor --watchlist watchlist.txt

Each run snapshots every watched token (CoinGecko market + on-chain pools /
holders, Solana RPC authority) into ``.monitor/<mint>.json`` and compares it
with the previous snapshot. A brief is written to ``reports/`` only when a
material change crosses a published threshold — price shock, liquidity
drain, holder concentration jump, authority change, or a sharp risk-score
drop. Quiet runs print one line and write nothing, so the agent can run on
a schedule (cron / Task Scheduler) without spamming its owner.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys

from . import config
from .cli import gather, resolve, score_report
from .coingecko import CoinGeckoClient
from .solana_rpc import SolanaRPC

# Material-change thresholds (published, deterministic).
PRICE_MOVE_PCT = 10.0        # |price change| since last snapshot
LIQUIDITY_DROP_PCT = 20.0    # top-pool reserves shrink
TOP10_JUMP_PP = 5.0          # top-10 holder share, percentage points
SCORE_DROP = 10.0            # overall risk score falls (risk rises)


def snapshot(report: dict) -> dict:
    """Flatten a scored report into the small dict the monitor diffs."""
    market = report.get("market") or {}
    onchain = report.get("onchain") or {}
    rpc = report.get("rpc") or {}
    pool = onchain.get("top_pool") or {}
    conc = onchain.get("concentration") or {}
    mint_info = rpc.get("mint_info") or {}
    return {
        "mint": report.get("mint"),
        "symbol": market.get("symbol") or onchain.get("symbol"),
        "taken_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "price_usd": market.get("price_usd"),
        "market_cap_usd": market.get("market_cap_usd"),
        "pool_reserve_usd": pool.get("reserve_usd"),
        "top10_pct": conc.get("top10_pct"),
        "mint_authority": mint_info.get("mint_authority"),
        "freeze_authority": mint_info.get("freeze_authority"),
        "authority_known": bool(mint_info) and mint_info.get("is_initialized") is not None,
        "overall_score": report.get("overall"),
        "band": report.get("band"),
    }


def _pct_change(old, new):
    if old in (None, 0) or new is None:
        return None
    return (new - old) / abs(old) * 100.0


def diff(old: dict, new: dict) -> list[str]:
    """Material-change alerts between two snapshots (empty = quiet)."""
    alerts: list[str] = []

    move = _pct_change(old.get("price_usd"), new.get("price_usd"))
    if move is not None and abs(move) >= PRICE_MOVE_PCT:
        alerts.append(f"Price moved {move:+.1f}% since last check "
                      f"(${old['price_usd']:.8g} -> ${new['price_usd']:.8g}).")

    drain = _pct_change(old.get("pool_reserve_usd"), new.get("pool_reserve_usd"))
    if drain is not None and drain <= -LIQUIDITY_DROP_PCT:
        alerts.append(f"Top-pool liquidity drained {drain:.1f}% "
                      f"(${old['pool_reserve_usd']:,.0f} -> ${new['pool_reserve_usd']:,.0f}).")

    if old.get("top10_pct") is not None and new.get("top10_pct") is not None:
        jump = new["top10_pct"] - old["top10_pct"]
        if jump >= TOP10_JUMP_PP:
            alerts.append(f"Holder concentration jumped {jump:+.1f}pp: top 10 now "
                          f"control {new['top10_pct']:.1f}% of supply.")

    if old.get("authority_known") and new.get("authority_known"):
        for field, label in (("mint_authority", "Mint authority"),
                             ("freeze_authority", "Freeze authority")):
            if old.get(field) != new.get(field):
                alerts.append(f"{label} changed: {old.get(field)!r} -> {new.get(field)!r}.")

    if old.get("overall_score") is not None and new.get("overall_score") is not None:
        drop = old["overall_score"] - new["overall_score"]
        if drop >= SCORE_DROP:
            alerts.append(f"Risk score dropped {drop:.1f} points "
                          f"({old['overall_score']:.1f} -> {new['overall_score']:.1f}, "
                          f"{new.get('band')}).")
    return alerts


def _state_path(state_dir: str, mint: str) -> str:
    return os.path.join(state_dir, f"{mint}.json")


def check_one(client, rpc, query: str, state_dir: str) -> tuple[dict, list[str], bool]:
    """Snapshot one token, diff vs stored state, persist. Returns
    (snapshot, alerts, is_first_run)."""
    mint, coin_id, _hit = resolve(client, query)
    if mint is None and coin_id is None:
        raise SystemExit(f"Could not resolve a Solana token from '{query}'.")
    report = score_report(gather(client, rpc, mint, coin_id))
    snap = snapshot(report)
    os.makedirs(state_dir, exist_ok=True)
    path = _state_path(state_dir, snap["mint"] or query)
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = json.load(fh)
    alerts = diff(old, snap) if old else []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(snap, fh, indent=2)
    return snap, alerts, old is None


def render_brief(rows: list[tuple[dict, list[str], bool]]) -> str:
    stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# Monitor brief — {stamp}", ""]
    for snap, alerts, first in rows:
        name = snap.get("symbol") or snap.get("mint")
        score = snap.get("overall_score")
        score_txt = f"{score:.1f}/100 ({snap.get('band')})" if score is not None else "n/a"
        lines.append(f"## {name} — risk score {score_txt}")
        if first:
            lines.append("- First snapshot stored; future runs alert only on material change.")
        elif alerts:
            lines.extend(f"- ⚠️ {a}" for a in alerts)
        else:
            lines.append("- No material change since last check.")
        lines.append("")
    lines.append("---")
    lines.append("Data provided by [CoinGecko](https://www.coingecko.com) "
                 "(market & on-chain data). Authority figures verified against "
                 "the Solana blockchain via public JSON-RPC. Automated research, "
                 "not financial advice.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.monitor",
        description="Watchlist monitor: alert only on material change.")
    parser.add_argument("queries", nargs="*",
                        help="Mint addresses or tickers to watch")
    parser.add_argument("--watchlist",
                        help="Text file, one mint/ticker per line (# = comment)")
    parser.add_argument("--state-dir",
                        default=os.path.join(config.PROJECT_ROOT, ".monitor"))
    parser.add_argument("--out-dir",
                        default=os.path.join(config.PROJECT_ROOT, "reports"))
    parser.add_argument("--always", action="store_true",
                        help="Write a brief even when nothing material changed")
    args = parser.parse_args(argv)

    queries = list(args.queries)
    if args.watchlist:
        with open(args.watchlist, encoding="utf-8") as fh:
            queries += [ln.strip() for ln in fh
                        if ln.strip() and not ln.strip().startswith("#")]
    if not queries:
        parser.error("give at least one mint/ticker or --watchlist")

    client, rpc = CoinGeckoClient(), SolanaRPC()
    rows = [check_one(client, rpc, q, args.state_dir) for q in queries]
    material = any(alerts or first for _s, alerts, first in rows)
    brief = render_brief(rows)
    print(brief)
    if material or args.always:
        os.makedirs(args.out_dir, exist_ok=True)
        stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M")
        out = os.path.join(args.out_dir, f"monitor-{stamp}.md")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(brief)
        print(f"[brief saved to {out}]", file=sys.stderr)
    else:
        print("[quiet run: no material change, no brief written]", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
