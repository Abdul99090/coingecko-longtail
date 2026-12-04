"""Transparent, rule-based risk scoring.

Every component returns a score in [0, 100] where 100 = lowest risk, plus a
human-readable explanation of exactly which inputs produced it. No black
box: the same rules are printed in every memo. A component whose inputs are
unavailable returns None and is excluded from the weighted overall score.
"""

from __future__ import annotations

import math

WEIGHTS = {
    "liquidity": 0.25,
    "holder_concentration": 0.25,
    "authority": 0.25,
    "volatility": 0.15,
    "maturity": 0.10,
}


def _interp(x: float, anchors: list[tuple[float, float]]) -> float:
    """Piecewise-linear interpolation over sorted (input, score) anchors."""
    if x <= anchors[0][0]:
        return anchors[0][1]
    for (x0, y0), (x1, y1) in zip(anchors, anchors[1:]):
        if x <= x1:
            if x1 == x0:
                return y1
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return anchors[-1][1]


def liquidity_score(top_pool_reserve_usd: float | None,
                    volume_24h_usd: float | None) -> tuple[float | None, str]:
    if top_pool_reserve_usd is None:
        return None, "No DEX pool data available."
    if top_pool_reserve_usd <= 0:
        return 2.0, "Top pool has ~zero reserves — effectively untradeable."
    # Log scale: $1k -> ~0, $10k -> 25, $100k -> 50, $1M -> 75, $10M+ -> 100.
    score = _interp(math.log10(top_pool_reserve_usd),
                    [(3.0, 0.0), (4.0, 25.0), (5.0, 50.0), (6.0, 75.0), (7.0, 100.0)])
    note = f"Top pool reserves ${top_pool_reserve_usd:,.0f}."
    if volume_24h_usd is not None:
        note += f" 24h volume ${volume_24h_usd:,.0f}."
        if top_pool_reserve_usd > 0 and volume_24h_usd / top_pool_reserve_usd > 20:
            score = max(0.0, score - 10)
            note += " Volume dwarfs pool depth (>20x) — slippage risk, -10."
    return round(score, 1), note


def concentration_score(top10_pct: float | None,
                        top1_pct: float | None = None) -> tuple[float | None, str]:
    if top10_pct is None:
        return None, "Holder distribution unavailable."
    score = _interp(top10_pct,
                    [(5.0, 98.0), (15.0, 85.0), (30.0, 65.0), (50.0, 42.0),
                     (70.0, 22.0), (90.0, 6.0), (100.0, 2.0)])
    note = f"Top 10 holders control {top10_pct:.1f}% of supply."
    if top1_pct is not None:
        note += f" Largest single holder {top1_pct:.1f}%."
        if top1_pct > 30:
            score = max(0.0, score - 10)
            note += " Single holder >30% — extra -10."
    return round(score, 1), note


def authority_score(mint_authority, freeze_authority,
                    known: bool = True) -> tuple[float | None, str]:
    if not known:
        return None, "Mint account unreadable — authority status unknown."
    mint_active = mint_authority is not None
    freeze_active = freeze_authority is not None
    if not mint_active and not freeze_active:
        return 100.0, "Mint and freeze authorities are both revoked (null) — supply is fixed and accounts cannot be frozen by an authority."
    if mint_active and freeze_active:
        return 15.0, "BOTH mint and freeze authorities are still active — supply can be inflated and holder accounts frozen."
    if mint_active:
        return 30.0, "Mint authority is still active — new supply can be minted. Freeze authority revoked."
    return 55.0, "Freeze authority is still active — holder accounts can be frozen. Mint authority revoked."


def volatility_score(change_24h_pct: float | None,
                     change_7d_pct: float | None,
                     ath_change_pct: float | None = None) -> tuple[float | None, str]:
    moves = []
    if change_24h_pct is not None:
        moves.append(abs(change_24h_pct))
    if change_7d_pct is not None:
        moves.append(abs(change_7d_pct) / 2.0)  # a week of movement counts half per-day
    if not moves:
        return None, "No price-change data available."
    worst = max(moves)
    score = _interp(worst,
                    [(1.0, 97.0), (3.0, 88.0), (6.0, 72.0), (12.0, 52.0),
                     (25.0, 30.0), (50.0, 12.0), (100.0, 3.0)])
    note = (f"Largest move: 24h {change_24h_pct:+.1f}%" if change_24h_pct is not None else "24h n/a")
    if change_7d_pct is not None:
        note += f", 7d {change_7d_pct:+.1f}%"
    note += "."
    if ath_change_pct is not None and ath_change_pct < -90:
        score = max(0.0, score - 8)
        note += f" Price is {ath_change_pct:.0f}% below its all-time high — -8."
    return round(score, 1), note


def maturity_score(market_cap_usd: float | None,
                   age_days: int | None = None) -> tuple[float | None, str]:
    if market_cap_usd is None and age_days is None:
        return None, "No market-cap or age data available."
    parts, notes = [], []
    if market_cap_usd is not None and market_cap_usd > 0:
        parts.append(_interp(math.log10(market_cap_usd),
                             [(5.0, 5.0), (6.0, 25.0), (7.0, 45.0), (8.0, 65.0),
                              (9.0, 85.0), (10.0, 97.0)]))
        notes.append(f"Market cap ${market_cap_usd:,.0f}.")
    if age_days is not None:
        parts.append(_interp(float(age_days),
                             [(7.0, 5.0), (30.0, 25.0), (180.0, 55.0),
                              (365.0, 75.0), (730.0, 95.0)]))
        notes.append(f"Token age ~{age_days} days.")
    return round(sum(parts) / len(parts), 1), " ".join(notes)


def overall_score(components: dict[str, float | None]) -> tuple[float | None, str]:
    total_weight, weighted = 0.0, 0.0
    for name, weight in WEIGHTS.items():
        value = components.get(name)
        if value is not None:
            weighted += value * weight
            total_weight += weight
    if total_weight == 0:
        return None, "Insufficient data"
    score = weighted / total_weight
    if score >= 75:
        band = "LOW RISK"
    elif score >= 55:
        band = "MODERATE RISK"
    elif score >= 35:
        band = "HIGH RISK"
    else:
        band = "VERY HIGH RISK"
    return round(score, 1), band
