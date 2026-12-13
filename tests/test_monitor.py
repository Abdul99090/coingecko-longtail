"""Offline tests for monitor diff/snapshot (no network, no API key).

Run: python -m unittest discover -s tests -v
"""

import unittest

from src.monitor import diff, snapshot

BASE = {
    "mint": "Mint111", "symbol": "TKN", "taken_at": "2026-12-13T00:00:00+00:00",
    "price_usd": 1.00, "market_cap_usd": 10_000_000,
    "pool_reserve_usd": 500_000, "top10_pct": 30.0,
    "mint_authority": None, "freeze_authority": None,
    "authority_known": True, "overall_score": 80.0, "band": "LOW RISK",
}


def variant(**changes):
    snap = dict(BASE)
    snap.update(changes)
    return snap


class DiffTests(unittest.TestCase):
    def test_quiet_when_nothing_material(self):
        self.assertEqual(diff(BASE, variant(price_usd=1.05,
                                            pool_reserve_usd=480_000,
                                            top10_pct=32.0,
                                            overall_score=76.0)), [])

    def test_price_shock_alerts_both_directions(self):
        self.assertEqual(len(diff(BASE, variant(price_usd=1.25))), 1)
        self.assertEqual(len(diff(BASE, variant(price_usd=0.80))), 1)

    def test_liquidity_drain_alerts_only_on_drop(self):
        self.assertEqual(len(diff(BASE, variant(pool_reserve_usd=350_000))), 1)
        self.assertEqual(diff(BASE, variant(pool_reserve_usd=900_000)), [])

    def test_concentration_jump_alerts(self):
        self.assertEqual(len(diff(BASE, variant(top10_pct=36.0))), 1)

    def test_authority_change_alerts_only_when_known(self):
        self.assertEqual(len(diff(BASE, variant(mint_authority="SomeKey"))), 1)
        unknown = variant(mint_authority="SomeKey", authority_known=False)
        self.assertEqual(diff(BASE, unknown), [])

    def test_score_drop_alerts(self):
        self.assertEqual(len(diff(BASE, variant(overall_score=65.0))), 1)

    def test_missing_values_never_alert(self):
        empty = variant(price_usd=None, pool_reserve_usd=None,
                        top10_pct=None, overall_score=None)
        self.assertEqual(diff(empty, empty), [])


class SnapshotTests(unittest.TestCase):
    def test_snapshot_flattens_report(self):
        report = {
            "mint": "Mint111", "overall": 71.8, "band": "MODERATE RISK",
            "market": {"symbol": "BONK", "price_usd": 0.000002,
                       "market_cap_usd": 166_000_000},
            "onchain": {"top_pool": {"reserve_usd": 181_349},
                        "concentration": {"top10_pct": 40.4}},
            "rpc": {"mint_info": {"mint_authority": None,
                                  "freeze_authority": None,
                                  "is_initialized": True}},
        }
        snap = snapshot(report)
        self.assertEqual(snap["symbol"], "BONK")
        self.assertEqual(snap["pool_reserve_usd"], 181_349)
        self.assertTrue(snap["authority_known"])
        self.assertEqual(snap["overall_score"], 71.8)


if __name__ == "__main__":
    unittest.main()
