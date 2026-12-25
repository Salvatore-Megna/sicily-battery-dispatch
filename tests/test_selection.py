"""Synthetic scores test the selection rules independently of the market results."""

from datetime import date, timedelta
from math import sqrt
from unittest import TestCase

from src.selection import GRID, ORIGINS, choose, decisions, inner_scores


def synthetic_rows():
    first = ORIGINS[0] - timedelta(days=84)
    for i in range(168):
        d = first + timedelta(days=i)
        spring = d == date(2026, 3, 29)
        for key in GRID:
            yield {"date": d.isoformat(), "slots": 92 if spring else 96, "key": key,
                   "net": 100, "mae": 2 if spring else 1, "mse": 4 if spring else 1}


class SelectionTests(TestCase):
    def test_calendar_and_weighted_metrics(self):
        rows = list(synthetic_rows())
        scores = inner_scores(rows, ORIGINS[0])["R_365_28_0"]
        self.assertEqual(scores["net"], 8400)
        self.assertAlmostEqual(scores["mae"], (83 * 96 + 92 * 2) / 8060)
        self.assertAlmostEqual(scores["rmse"], sqrt((83 * 96 + 92 * 4) / 8060))
        choices = list(decisions(rows))
        self.assertEqual(len(choices), 16)
        self.assertEqual([(b - a).days + 1 for a, b, *_ in choices[::4]], [28, 28, 28, 7])

    def test_future_margin_can_only_change_a_later_choice(self):
        rows = list(synthetic_rows())
        before = list(decisions(rows))
        for row in rows:
            if row["date"] == ORIGINS[0].isoformat() and row["key"] == "R_84_7_0":
                row["net"] += 500
        after = list(decisions(rows))
        self.assertEqual(before[:4], after[:4])
        self.assertEqual(after[4][-1], "R_84_7_0")
        self.assertNotEqual(before[4], after[4])
        self.assertEqual(before[5], after[5])  # lambda-only keeps window and refit fixed

    def test_one_sided_extension_and_ties(self):
        scores = {key: {"net": 0, "mae": 4, "rmse": 5} for key in GRID}
        self.assertEqual(choose(scores, "R_value"), ("R_365_28_-6", "R_365_28_-8"))
        scores["R_84_7_2"]["net"] = 1
        scores["R_84_7_4"]["net"] = 2
        scores["R_365_28_-7"]["net"] = 3  # outside the allowed upper extension
        self.assertEqual(choose(scores, "R_value"), ("R_84_7_2", "R_84_7_4"))
        scores["R_84_28_0"]["mae"] = 2
        scores["R_365_7_-8"]["mae"] = 1  # no extension when the winner is interior
        self.assertEqual(choose(scores, "R_mae"), ("R_84_28_0", "R_84_28_0"))
        self.assertEqual(choose(scores, "R_rmse"), ("R_365_28_-6", "R_365_28_-8"))

    def test_missing_duplicate_or_malformed_observation_fails(self):
        rows = list(synthetic_rows())
        invalid = [rows[1:], [rows[0], *rows]]
        for change in ({"slots": 95}, {"net": float("inf")}, {"last_input": rows[0]["date"]}):
            invalid.append([{**rows[0], **change}, *rows[1:]])
        for sample in invalid:
            with self.assertRaises(ValueError):
                inner_scores(sample, ORIGINS[0])
