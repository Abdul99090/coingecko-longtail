"""Render a due-diligence memo (Markdown) from a gathered report dict.

Every figure in the memo is copied from a recorded source response; the
Sources section lists each endpoint and when it was fetched, and the memo
carries the required CoinGecko attribution.
"""

from __future__ import annotations

import datetime as _dt


def _fmt_usd(value) -> str:
    if value is None:
        return "n/a"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if abs(value) >= 1:
        return f"${value:,.2f}"
    return f"${value:.8f}".rstrip("0").rstrip(".") if value else "$0"


def _fmt_pct(value) -> str:
    if value is None:
        return "n/a"
    try:
        return f"{float(value):+.2f}%"
    except (TypeError, ValueError):
        return "n/a"


def _ts(epoch: float | None) -> str:
    if not epoch:
        return "unknown time"
    return _dt.datetime.fromtimestamp(epoch, _dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def render(report: dict) -> str:
    m = report["market"]
    oc = report["onchain"]
    rpc = report["rpc"]
    scores = report["scores"]
    overall, band = report["overall"], report["band"]
    generated = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = []
    lines.append(f"# Due-Diligence Memo — {m.get('name') or oc.get('name') or 'Unknown token'}"
                 f" ({m.get('symbol') or oc.get('symbol') or '?'})")
    lines.append("")
    lines.append(f"- **Mint address (Solana):** `{report['mint']}`")
    if report.get("coin_id"):
        lines.append(f"- **CoinGecko coin id:** `{report['coin_id']}`")
    lines.append(f"- **Generated:** {generated}")
    lines.append(f"- **Overall risk score:** **{overall if overall is not None else 'n/a'} / 100 — {band}**"
                 " (100 = lowest risk; weighted mean of the components below)")
    lines.append("")

    lines.append("## Market snapshot (CoinGecko)")
    lines.append("")
    lines.append(f"- Price: **{_fmt_usd(m.get('price_usd'))}** "
                 f"(24h {_fmt_pct(m.get('change_24h_pct'))}, 7d {_fmt_pct(m.get('change_7d_pct'))})")
    lines.append(f"- Market cap: {_fmt_usd(m.get('market_cap_usd'))}"
                 + (f" (rank #{m['market_cap_rank']})" if m.get("market_cap_rank") else ""))
    lines.append(f"- Fully diluted valuation: {_fmt_usd(m.get('fdv_usd'))}")
    lines.append(f"- 24h trading volume: {_fmt_usd(m.get('volume_24h_usd'))}")
    if m.get("ath_change_pct") is not None:
        lines.append(f"- Distance from all-time high: {_fmt_pct(m.get('ath_change_pct'))}")
    if oc.get("total_supply_ui") is not None:
        lines.append(f"- Total supply (CoinGecko on-chain): {oc['total_supply_ui']:,.4f} "
                     f"{oc.get('symbol') or ''}".rstrip())
    lines.append("")

    lines.append("## Liquidity (CoinGecko on-chain pools)")
    lines.append("")
    pool = oc.get("top_pool") or {}
    if pool:
        lines.append(f"- Top pool: **{pool.get('name') or 'unknown'}** on {pool.get('dex') or 'unknown DEX'}")
        lines.append(f"- Pool reserves: **{_fmt_usd(pool.get('reserve_usd'))}**")
        lines.append(f"- Pool 24h volume: {_fmt_usd(pool.get('volume_24h_usd'))}")
        lines.append(f"- Pools tracked for this token: {oc.get('pool_count', 0)}")
    else:
        lines.append("- No pool data available.")
    lines.append("")

    lines.append("## Holder concentration")
    lines.append("")
    conc = oc.get("concentration") or {}
    if conc.get("top10_pct") is not None:
        lines.append(f"- CoinGecko top holders: top 10 control **{conc['top10_pct']:.1f}%** of supply"
                     + (f"; largest holder {conc['top1_pct']:.1f}%" if conc.get("top1_pct") is not None else "")
                     + (f"; {conc['holder_count']:,} holders total" if conc.get("holder_count") else ""))
    else:
        lines.append("- CoinGecko holder distribution unavailable.")
    cross = rpc.get("largest_summary") or {}
    if cross.get("top10_pct") is not None:
        lines.append(f"- Cross-check via Solana RPC largest accounts: top 10 accounts hold "
                     f"**{cross['top10_pct']:.1f}%** of supply "
                     f"({cross.get('accounts_listed', 0)} largest accounts listed).")
        lines.append("  (Largest *accounts* include exchange/pool wallets, so this is an upper bound "
                     "on individual-holder concentration.)")
    lines.append("")

    lines.append("## Authority & supply (Solana RPC, verified on-chain)")
    lines.append("")
    mi = rpc.get("mint_info") or {}
    if mi:
        lines.append(f"- Mint authority: **{mi.get('mint_authority') or 'REVOKED (null)'}**")
        lines.append(f"- Freeze authority: **{mi.get('freeze_authority') or 'REVOKED (null)'}**")
        lines.append(f"- Decimals: {mi.get('decimals')}")
    sup = rpc.get("supply") or {}
    if sup.get("uiAmountString") or sup.get("uiAmount") is not None:
        lines.append(f"- On-chain total supply: {sup.get('uiAmountString') or sup.get('uiAmount')}")
    lines.append("")

    lines.append("## Risk score breakdown")
    lines.append("")
    lines.append("| Component | Score /100 | Basis |")
    lines.append("|---|---|---|")
    labels = {"liquidity": "Liquidity", "holder_concentration": "Holder concentration",
              "authority": "Authority (mint/freeze)", "volatility": "Volatility",
              "maturity": "Maturity (size/age)"}
    for key in ("liquidity", "holder_concentration", "authority", "volatility", "maturity"):
        entry = scores.get(key) or (None, "")
        value = entry[0]
        lines.append(f"| {labels[key]} | {value if value is not None else 'n/a'} | {entry[1]} |")
    lines.append("")
    lines.append("Scoring rules are deterministic and published in `src/scoring.py` — "
                 "the same inputs always produce the same memo.")
    lines.append("")

    if report.get("gaps"):
        lines.append("## Data gaps")
        lines.append("")
        for gap in report["gaps"]:
            lines.append(f"- {gap}")
        lines.append("")

    lines.append("## Sources")
    lines.append("")
    for source in report.get("sources", []):
        lines.append(f"- {source['label']}: `{source['endpoint']}` — fetched {_ts(source['fetched_at'])}")
    lines.append("")
    lines.append("---")
    lines.append("Data provided by [CoinGecko](https://www.coingecko.com) (market & on-chain data). "
                 "Authority and supply figures are verified independently against the Solana "
                 "blockchain via public JSON-RPC. This memo is automated research, not financial advice.")
    lines.append("")
    return "\n".join(lines)
