"""e11 Priority 0: multi-tier backend-cluster recalibration and regime-shift alarm.

Covers the 2026-12-21 band change (`high` floor 12,000 -> 11,000 plus an explicit
`main_lo` / `main_hi` split), the multi-tier paired adjustment estimator, and the
`baseline_tokens` regime-shift detector. Written as a separate module so it does not
collide with edits to `test_analytics_metrics_core.py`.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
for _c in ("analytics", "maintenance", "runners", "review"):
    _cp = str(PROJECT_ROOT / "scripts" / _c)
    if _cp not in sys.path:
        sys.path.insert(0, _cp)

import metrics_core as mc  # noqa: E402


def _pair(case_id, cand_cluster, ctrl_cluster, cand_del, ctrl_del):
    return {
        "case_id": case_id,
        "cand_cluster": cand_cluster,
        "cluster": ctrl_cluster,
        "cand_delivered": cand_del,
        "ctrl_delivered": ctrl_del,
    }


class BandRecalibrationTests(unittest.TestCase):
    def test_2026_12_20_upper_tier_stays_high(self) -> None:
        # e10 w4-w6 upper tier median was 11,849 tokens; the old `high >= 12000` floor
        # silently reclassified the whole tier into `mid`.
        self.assertEqual(mc.HIGH_TIER_FLOOR_TOKENS, 11000.0)
        cand = 3869  # e10b1 exact o200k_base token count
        self.assertEqual(
            mc.classify_backend_cluster(11849 + cand, 6912, candidate_tokens=cand), "high_cached"
        )
        self.assertEqual(
            mc.classify_backend_cluster(12126 + cand, 6912, candidate_tokens=cand), "high_cached"
        )
        self.assertEqual(
            mc.classify_backend_cluster(11849 + cand, 0, candidate_tokens=cand), "high_uncached"
        )
        # and the legacy labels still reproduce the old misclassification on purpose
        self.assertEqual(
            mc.classify_backend_cluster(11849 + cand, 6912, candidate_tokens=cand, legacy=True),
            "mid_cached",
        )

    def test_main_tier_split_separates_the_two_days(self) -> None:
        # 12-20 main p95 = 5,403 < split 5,450 < 12-19 main p05 = 5,511
        self.assertEqual(mc.MAIN_TIER_SPLIT_TOKENS, 5450.0)
        cand = 3869
        self.assertEqual(
            mc.classify_backend_cluster(5380 + cand, 6912, candidate_tokens=cand), "main_lo_cached"
        )
        self.assertEqual(
            mc.classify_backend_cluster(5529 + cand, 6912, candidate_tokens=cand), "main_hi_cached"
        )
        self.assertEqual(
            mc.classify_backend_cluster(5380 + cand, 0, candidate_tokens=cand), "main_lo_uncached"
        )

    def test_band_helpers_and_family_map(self) -> None:
        self.assertEqual(mc.backend_cluster_band(5380.0), "main_lo")
        self.assertEqual(mc.backend_cluster_band(5529.0), "main_hi")
        self.assertEqual(mc.backend_cluster_band(9000.0), "mid")
        self.assertEqual(mc.backend_cluster_band(12000.0), "high")
        self.assertIsNone(mc.backend_cluster_band(-1.0))
        self.assertIsNone(mc.backend_cluster_band(None))
        self.assertEqual(mc.backend_cluster_family("main_lo"), "main")
        self.assertEqual(mc.backend_cluster_family("main_hi"), "main")
        self.assertEqual(mc.backend_cluster_family("high"), "high")
        self.assertIsNone(mc.backend_cluster_family(None))
        self.assertEqual(mc.backend_cluster_baseline(9387, 3869), 9387.0 - 3869.0)
        self.assertIsNone(mc.backend_cluster_baseline(None, 3869))
        self.assertIsNone(mc.backend_cluster_baseline(9387, None))

    def test_legacy_map_covers_every_multi_tier_label(self) -> None:
        for name in mc.BACKEND_CLUSTERS:
            if name == "other":
                continue
            # `main_lo_*` / `main_hi_*` collapse onto `main_*`; every other band keeps its
            # own name, so the map only has to carry the four renamed entries.
            mapped = mc.LEGACY_BACKEND_CLUSTER_MAP.get(name, name)
            self.assertIn(mapped, mc.LEGACY_BACKEND_CLUSTERS, name)
        self.assertEqual(len(mc.LEGACY_BACKEND_CLUSTER_MAP), 4)
        for name, legacy in mc.LEGACY_BACKEND_CLUSTER_MAP.items():
            self.assertIn(name, mc.BACKEND_CLUSTERS, name)
            self.assertTrue(legacy.startswith("main_"), legacy)


class BaselineShiftDetectorTests(unittest.TestCase):
    @staticmethod
    def _rows(values, cached=True):
        return [{"baseline_tokens": v, "cached": cached} for v in values]

    def test_tier_tightening_trips_the_alarm_with_sub_band_crossing(self) -> None:
        before = self._rows([12126] * 40 + [5529] * 60)
        after = self._rows([11849] * 40 + [5380] * 60)
        res = mc.detect_baseline_shift([("2026-12-19", before), ("2026-12-20", after)])
        self.assertTrue(res["alert"])
        self.assertEqual(res["n_shifts"], 2)
        by_family = {s["family"]: s for s in res["shifts"]}
        self.assertAlmostEqual(by_family["high"]["delta_tokens"], -277.0, places=6)
        self.assertFalse(by_family["high"]["sub_band_crossing"])
        # the main tier moves across its own sub-band boundary; a per-band detector misses it
        self.assertAlmostEqual(by_family["main"]["delta_tokens"], -149.0, places=6)
        self.assertTrue(by_family["main"]["sub_band_crossing"])
        self.assertEqual(by_family["main"]["band_before"], "main_hi")
        self.assertEqual(by_family["main"]["band_after"], "main_lo")

    def test_small_movement_does_not_alert(self) -> None:
        before = self._rows([12126] * 20)
        after = self._rows([12100] * 20)
        res = mc.detect_baseline_shift([("a", before), ("b", after)])
        self.assertFalse(res["alert"])
        self.assertEqual(res["n_shifts"], 0)

    def test_profile_reports_band_and_family_counts(self) -> None:
        rows = self._rows([5380] * 10 + [5529] * 5 + [12000] * 3)
        prof = mc.baseline_tier_profile(rows)
        self.assertEqual(prof["n_rows"], 18)
        self.assertEqual(prof["tiers"]["main_lo"]["n"], 10)
        self.assertEqual(prof["tiers"]["main_hi"]["n"], 5)
        self.assertEqual(prof["tiers"]["high"]["n"], 3)
        fam = prof["families"]["main"]
        self.assertEqual(fam["n"], 15)
        self.assertEqual(fam["band_counts"], {"main_lo": 10, "main_hi": 5})
        self.assertEqual(fam["median_band"], "main_lo")
        self.assertAlmostEqual(fam["cached_share"], 1.0, places=9)


class MultitierPairedAdjustedTests(unittest.TestCase):
    def test_two_cluster_drift_matches_the_single_dummy_estimator(self) -> None:
        pairs = []
        idx = 0

        def add(n, cand_cluster, ctrl_cluster, cand_del, ctrl_del):
            nonlocal idx
            for _ in range(n):
                pairs.append(_pair(f"c{idx:03d}", cand_cluster, ctrl_cluster, cand_del, ctrl_del))
                idx += 1

        add(50, "main_lo_uncached", "main_lo_cached", False, True)
        add(10, "main_lo_uncached", "main_lo_cached", False, False)
        add(20, "main_lo_cached", "main_lo_uncached", False, False)
        add(40, "main_lo_cached", "main_lo_cached", True, False)

        multi = mc.paired_backend_multitier_adjusted_summary(pairs, n_boot=200, n_perm=200, seed=7)
        self.assertEqual(multi["reference_cluster"], "main_lo_cached")
        self.assertEqual(multi["active_clusters"], ["main_lo_uncached"])
        self.assertAlmostEqual(multi["alpha_point"], 0.15, places=6)
        self.assertAlmostEqual(multi["betas"]["main_lo_uncached"]["point"], -0.7, places=6)
        self.assertTrue(multi["betas_identified"])
        self.assertLess(multi["unadjusted_pair_mean_delta"], 0.0)
        self.assertAlmostEqual(multi["share_pairs_with_routing_drift"], 80 / 120, places=6)

        legacy = mc.paired_backend_adjusted_summary(pairs, n_boot=200, n_perm=200, seed=7)
        self.assertAlmostEqual(legacy["alpha_point"], multi["alpha_point"], places=9)
        self.assertAlmostEqual(legacy["beta_point"], -0.7, places=6)

    def test_three_cluster_drift_is_absorbed(self) -> None:
        pairs = []
        idx = 0

        def add(n, cand_cluster, ctrl_cluster, cand_del, ctrl_del):
            nonlocal idx
            for _ in range(n):
                pairs.append(_pair(f"d{idx:03d}", cand_cluster, ctrl_cluster, cand_del, ctrl_del))
                idx += 1

        add(30, "high_cached", "high_cached", True, False)
        add(30, "main_lo_cached", "main_lo_cached", False, False)
        add(25, "high_cached", "main_lo_cached", False, True)
        add(15, "main_lo_cached", "high_cached", False, False)

        out = mc.paired_backend_multitier_adjusted_summary(pairs, n_boot=300, n_perm=1000, seed=5)
        self.assertEqual(out["reference_cluster"], "high_cached")
        self.assertEqual(out["active_clusters"], ["main_lo_cached"])
        self.assertTrue(out["betas_identified"])
        # routing-adjusted intercept sits above the unadjusted paired mean
        self.assertGreater(out["alpha_point"], out["unadjusted_pair_mean_delta"])
        self.assertAlmostEqual(out["unadjusted_pair_mean_delta"], 0.05, places=9)
        self.assertAlmostEqual(out["alpha_point"], 0.1153846153846154, places=6)

    def test_no_drift_falls_back_to_the_paired_mean(self) -> None:
        pairs = [
            _pair("a", "main_lo_cached", "main_lo_cached", True, False),
            _pair("b", "main_lo_cached", "main_lo_cached", False, False),
        ]
        out = mc.paired_backend_multitier_adjusted_summary(pairs, n_boot=50, n_perm=50, seed=3)
        self.assertEqual(out["active_clusters"], [])
        self.assertFalse(out["betas_identified"])
        self.assertAlmostEqual(out["alpha_point"], 0.5, places=9)
        self.assertEqual(out["share_pairs_with_routing_drift"], 0.0)

    def test_missing_cluster_pairs_are_dropped_and_counted(self) -> None:
        pairs = [
            _pair("a", None, "main_lo_cached", True, False),
            _pair("b", "main_lo_cached", None, False, False),
            _pair("c", "main_lo_cached", "main_lo_cached", True, True),
            _pair("c", "main_lo_cached", "main_lo_cached", True, False),
        ]
        out = mc.paired_backend_multitier_adjusted_summary(pairs, n_boot=50, n_perm=50, seed=3)
        self.assertEqual(out["n_pairs_total"], 4)
        self.assertEqual(out["n_pairs_missing_cluster"], 2)
        self.assertEqual(out["n_pairs_used"], 2)
        self.assertEqual(out["n_cases"], 1)
        self.assertAlmostEqual(out["alpha_point"], 0.5, places=9)

        keep = mc.paired_backend_multitier_adjusted_summary(
            pairs, n_boot=50, n_perm=50, seed=3, drop_missing_cluster=False
        )
        self.assertEqual(keep["n_pairs_used"], 4)
        self.assertEqual(keep["n_pairs_missing_cluster"], 0)

    def test_empty_input_and_seeded_determinism(self) -> None:
        empty = mc.paired_backend_multitier_adjusted_summary([], n_boot=10, n_perm=10)
        self.assertEqual(empty["n_cases"], 0)
        self.assertIsNone(empty["alpha_point"])
        self.assertFalse(empty["significant_same_sign"])

        pairs = [_pair(f"c{i:02d}", "main_lo_cached", "main_lo_cached", True, False) for i in range(30)]
        first = mc.paired_backend_multitier_adjusted_summary(pairs, n_boot=200, n_perm=400, seed=11)
        second = mc.paired_backend_multitier_adjusted_summary(pairs, n_boot=200, n_perm=400, seed=11)
        self.assertEqual(first["p_permutation"], second["p_permutation"])
        self.assertEqual(first["alpha_ci"], second["alpha_ci"])
        self.assertAlmostEqual(first["alpha_point"], 1.0, places=9)
        self.assertTrue(first["significant_same_sign"])

    def test_legacy_low_delivery_set_covers_both_labelings(self) -> None:
        # the single-dummy estimator must still identify drift after the recalibration
        pairs = [
            _pair("a", "main_hi_uncached", "main_hi_cached", False, True),
            _pair("b", "main_hi_cached", "main_hi_cached", True, False),
        ]
        out = mc.paired_backend_adjusted_summary(pairs, n_boot=50, n_perm=50, seed=3)
        self.assertTrue(out["beta_identified"])
        self.assertIn("main_hi_uncached", out["low_delivery_clusters"])
        self.assertIn("main_lo_uncached", out["low_delivery_clusters"])
        self.assertIn("main_uncached", out["low_delivery_clusters"])


if __name__ == "__main__":
    unittest.main()
