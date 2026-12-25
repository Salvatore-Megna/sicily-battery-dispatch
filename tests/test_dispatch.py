"""Small, deterministic examples. None of the prices below are market observations."""

from datetime import date, datetime, timedelta
from itertools import product
from unittest import TestCase

import numpy as np

from src.sicily.dispatch import Battery, optimise, settle
from src.sicily.forecast import fit_boost, fit_ridge, rolling, scores, select
from src.sicily.prices import HISTORY, ROME, START, STOP, VALIDATION, Design, design, timestamps


class DispatchTests(TestCase):
    def test_lower_mae_can_reduce_margin(self):
        # The second forecast misses the price spread that would cover losses and wear.
        realised = np.array([60.0, 80.0])
        wide = np.array([100.0, 140.0])
        flat = np.array([71.0, 69.0])
        self.assertEqual(scores(realised, wide)["mae"], 50)
        self.assertEqual(scores(realised, flat)["mae"], 11)
        np.testing.assert_array_equal(optimise(wide), [4, -4])
        np.testing.assert_array_equal(optimise(flat), [0, 0])
        self.assertAlmostEqual(settle(realised, optimise(wide)).margin, 9.042105263)
        self.assertEqual(settle(realised, optimise(flat)).margin, 0)

    def test_dispatch_agrees_with_exhaustive_search(self):
        # A tiny battery allows exhaustive enumeration with an independent cash-flow formula.
        cfg = Battery(capacity_mwh=1, power_mw=3, steps=4)
        prices = [-20, 90, 8, 120, 10]
        best = 0
        for changes in product(range(-3, 3), repeat=len(prices)):
            if sum(changes) or sum(max(0, -m) for m in changes) > 4:
                continue
            states = 2 + np.cumsum(changes)
            if states.min() < 0 or states.max() > 4:
                continue
            cash = sum(-m / 4 * (p / 0.95 if m > 0 else (p - 4) * 0.95)
                       for m, p in zip(changes, prices))
            best = max(best, cash)
        schedule = optimise(prices, cfg)
        self.assertAlmostEqual(settle(prices, schedule, cfg).margin, best)

    def test_grid_power_and_terminal_state(self):
        self.assertEqual(Battery().max_steps, (4, 5))
        self.assertEqual(Battery(steps=120).max_steps, (14, 15))
        self.assertEqual(Battery(capacity_mwh=20).max_steps, (2, 2))
        for bad in ([5, -5], [1, -2], [4, -4] * 11, [4] * 6 + [-4] * 6):
            with self.assertRaises(ValueError):
                settle([50] * len(bad), bad)

    def test_idle_tie_and_negative_realised_margin(self):
        np.testing.assert_array_equal(optimise([0, 0, 0], Battery(wear_eur_mwh=0)), [0, 0, 0])
        self.assertLess(settle([110, 30], optimise([30, 110])).margin, 0)
        with self.assertRaises(ValueError):
            optimise([50, np.nan])


class ForecastTests(TestCase):
    def test_intercept_and_penalty_scale(self):
        x = np.array([[0, 4], [2, 4]], dtype=float)
        y = np.array([1.0, 3.0])
        np.testing.assert_allclose(fit_ridge(x, y, 1)(x), [1.5, 2.5])
        np.testing.assert_allclose(fit_boost(x, y, 50)(x), [2, 2])  # too few rows to split

    def test_selection_cannot_depend_on_historical_evaluation(self):
        dates = np.array([START + timedelta(days=k) for k in range(7, 426)])
        y = np.arange(len(dates), dtype=float) % 7
        x = np.column_stack((y % 3, y % 4))
        data = Design(dates, x, y, ())
        chosen, metrics = select(data)
        y[dates >= HISTORY] = 1e5
        x[dates >= HISTORY] = -1e5
        self.assertEqual(select(data), (chosen, metrics))

    def test_refits_respect_calendar_even_when_a_day_is_missing(self):
        dates = [START + timedelta(days=k) for k in range(426)]
        dates.remove(date(2026, 8, 7))
        y = np.array([(d - START).days for d in dates])
        sample = Design(np.array(dates), y[:, None], y, ())
        windows = []

        def observe(x, labels, parameter):
            windows.append((int(labels.min()), int(labels.max()), len(labels)))
            return lambda block: np.full(len(block), labels.max())

        result = rolling(sample, HISTORY, STOP, {"latest": (observe, None)})
        self.assertEqual([last + 1 for _, last, _ in windows], [273, 301, 329, 357, 385, 413])
        self.assertEqual(windows[-1], (48, 412, 364))
        self.assertTrue(np.all(result["latest"] < y[np.array(dates) >= HISTORY]))


class DeliveryCalendarTests(TestCase):
    @classmethod
    def setUpClass(cls):
        grid = timestamps()
        assert len(grid) == 40900
        # The row index makes every interval traceable, including the repeated hour.
        cls.prices = np.arange(len(grid), dtype=float)
        cls.dates = np.array([datetime.fromtimestamp(t, ROME).date() for t in grid])
        cls.prices[cls.dates == date(2026, 8, 7)] = np.nan
        cls.data = design(cls.prices)

    def test_periods_and_exclusions(self):
        d = self.data
        self.assertEqual(d.x.shape, (39748, 28))
        self.assertEqual(d.excluded, tuple(date(2026, 8, k) for k in (7, 8, 9, 10, 14)))
        self.assertEqual((d.dates < VALIDATION).sum(), 16800)
        self.assertEqual(((d.dates >= VALIDATION) & (d.dates < HISTORY)).sum(), 8736)
        self.assertEqual((d.dates >= HISTORY).sum(), 14212)

    def test_dst_affects_lags_only(self):
        d = self.data
        spring = date(2026, 3, 29)
        autumn = date(2026, 10, 25)
        for day, expected in [(spring, 92), (autumn, 100)]:
            observed = d.y[d.dates == day]
            self.assertEqual(len(observed), expected)
            np.testing.assert_array_equal(observed, self.prices[self.dates == day])
        monday_lags = d.x[d.dates == spring + timedelta(days=1), 0]
        np.testing.assert_allclose(monday_lags[8:12], monday_lags[7] + np.arange(1, 5) / 5)
        sunday_lags = d.x[d.dates == autumn, 0]
        np.testing.assert_array_equal(sunday_lags[8:12], sunday_lags[12:16])
