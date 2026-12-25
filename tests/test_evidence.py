"""Regression checks for the reported results, independent of the JavaScript UI."""
import unittest
from copy import deepcopy
from datetime import date

import numpy as np

from src.evidence.figure import cumulative, render
from src.evidence.results import (
    ROOT, Account, base_days, bounds, development, historical, load,
)


class ReportChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.study, cls.extra, cls.intervals = load()
        cls.hist = historical(cls.base, cls.study)
        cls.dev = development(cls.base, cls.study, cls.extra)

    def test_exact_parity_between_languages(self):
        self.assertEqual(load("it"), load("en"))

    def test_holdout_and_paired_calendar(self):
        pairs = base_days(self.base)
        self.assertEqual(len(pairs), 148)
        self.assertEqual(sum(r.margin > b.margin for d, r, b in pairs), 114)
        self.assertEqual(sum(100 if d == date(2026, 10, 25) else 96 for d, *_ in pairs), 14212)
        _, r, b = next(p for p in pairs if p[0] == date(2026, 11, 26))
        self.assertAlmostEqual(r.margin, -640.86, places=2)
        self.assertAlmostEqual(b.margin, -228.04, places=2)

    def test_reject_incomplete_calendar_and_wrong_margin(self):
        broken = deepcopy(self.base)
        broken["s"]["base"]["pairs"][1] = broken["s"]["base"]["pairs"][0]
        with self.assertRaises(ValueError):
            base_days(broken)
        with self.assertRaises(ValueError):
            Account(10, 5, 1, 5)

    def test_reconcile_equal_sales_volume(self):
        h = self.hist
        self.assertEqual(h["ridge_mwh"], h["d1_mwh"])
        self.assertEqual(h["ridge_mwh"], 1406)
        self.assertEqual(h["wear_savings_eur"], 0)
        self.assertAlmostEqual(h["charging_savings_eur"], 16537.18, places=2)
        self.assertAlmostEqual(h["extra_revenue_eur"], 7955.81, places=2)
        self.assertAlmostEqual(h["margin_gain_eur"], 24492.99, places=2)
        self.assertAlmostEqual(h["charging_share_pct"], 67.5, places=1)

    def test_boosting_counterexample(self):
        self.assertAlmostEqual(self.hist["boost_vs_week_mae_pct"], -12.2, places=1)
        self.assertEqual(round(self.hist["boost_vs_week_eur"]), -14456)

    def test_block_intervals(self):
        np.testing.assert_allclose(self.hist["ci95_eur"], self.extra["intervallo"], rtol=0, atol=1e-6)
        np.testing.assert_allclose(self.dev["ci95_eur"], self.base["c"][0][3:], rtol=0, atol=1e-6)
        np.testing.assert_allclose(self.dev["simultaneous95_eur"], self.intervals["NN_value"], rtol=0, atol=1e-6)
        self.assertLess(self.dev["ci95_eur"][0], 0)
        self.assertGreater(self.dev["ci95_eur"][1], self.dev["threshold_eur"])
        with self.assertRaises(ValueError):
            bounds([np.nan], 1)

    def test_development_is_separate(self):
        d = self.dev
        self.assertEqual((d["days"], d["comparisons"]), (91, 14))
        self.assertEqual(d["threshold_eur"], 910)
        self.assertAlmostEqual(d["corrector_eur"], 416.74, places=2)
        self.assertAlmostEqual(d["corrector_mae_pct"], -5.11, places=2)
        self.assertEqual((d["lower_mae_days"], d["lower_mae_and_lower_margin_days"]), (61, 19))
        self.assertEqual(round(d["spread_vs_ridge_eur"]), -5937)
        self.assertEqual(round(d["spread_vs_dnn_eur"]), -2229)
        self.assertLess(self.extra["simultanei"]["DNN"][1], 0)
        self.assertGreater(self.extra["simultanei"]["DNN"][2], 0)

    def test_both_figures_match_the_daily_accounts(self):
        series = cumulative(self.base)
        for lang in ("it", "en"):
            figure = ROOT / "assets" / f"preview-{lang}.svg"
            self.assertEqual(render(series, lang).encode(), figure.read_bytes())
