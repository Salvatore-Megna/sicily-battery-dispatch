"""Synthetic checks of the optional neural module. No market data required."""
import unittest
import numpy as np
try:
    import torch
except ModuleNotFoundError as e:
    if e.name != "torch":
        raise
    raise unittest.SkipTest("Optional neural checks require PyTorch CPU") from e
from src import neural as n


class NeuralTests(unittest.TestCase):
    def test_linear_equivalence(self):
        rng = np.random.default_rng(128)
        x, y = rng.normal(size=(28, 8)), rng.normal(size=(28, 24))
        xp = rng.normal(size=(4, 8))
        i, j = np.triu_indices(24, 1)
        x, xp = x - x.mean(0), xp - x.mean(0)
        a = xp @ np.linalg.solve(x.T @ x + len(x) * 0.01 * np.eye(8), x.T)

        def ridge(t):
            return t.mean(0) + a @ (t - t.mean(0))

        forecasts = ridge(y)
        direct = ridge(y[:, j] - y[:, i])
        np.testing.assert_allclose(direct, forecasts[:, j] - forecasts[:, i], atol=1e-12)
        err = rng.normal(size=(4, 24))
        pair_loss = np.square(err[:, j] - err[:, i]).sum(1)
        np.testing.assert_allclose(pair_loss, 24 * np.square(err - err.mean(1, keepdims=True)).sum(1))

    def test_spread_is_margin_error(self):
        """Check the 132 directions by constructing each quarter-hour schedule."""
        rng = np.random.default_rng(773)
        past, y, pred = rng.normal(100, 54, size=(3, 96))
        w = n.pair_weights(torch.tensor(past[None])).numpy()[0]
        self.assertAlmostEqual(w.sum(), 1)
        self.assertEqual(np.count_nonzero(w), 132)
        self.assertEqual(float(np.trace(w)), 0.0)
        sigma, expected, raw = 37.0, 0.0, np.zeros_like(w)
        for i in range(12):
            for j in range(12):
                if i == j:
                    continue
                delta = np.zeros(96)
                delta[8*i:8*(i+1)] = 0.25
                delta[8*j:8*(j+1)] = -0.25
                purchases = np.maximum(delta, 0) / 0.95
                sales = np.maximum(-delta, 0) * 0.95
                soc = 5 + delta.cumsum()
                self.assertTrue(np.all((soc >= 3) & (soc <= 7)))
                self.assertEqual(soc[-1], 5.0)
                self.assertTrue(np.all(purchases * sales == 0))
                self.assertLessEqual(max(purchases.max(), sales.max()) / 0.25, 5)
                self.assertAlmostEqual(sales.sum() / 0.95 / 10, 0.2)

                def value(p):
                    return (p - 4.0) @ sales - p @ purchases

                z = value(past) / (2 * 20.0)
                raw[i, j] = np.exp(z) / (1 + np.exp(-z))
                expected += w[i, j] * ((value(pred) - value(y)) / (2 * sigma)) ** 2
        np.testing.assert_allclose(raw / raw.sum(), w, atol=1e-13)
        computed = n.spread_penalty(torch.tensor((pred-y)/sigma), torch.tensor(w[None]))
        self.assertAlmostEqual(float(computed), expected, places=12)

    def test_spread_distinguishes_errors_of_equal_size(self):
        past = torch.zeros(1, 96)
        past[:, :8] = -100
        past[:, -8:] = 150
        w = n.pair_weights(past)
        a = torch.zeros_like(past)
        a[:, :8] = 1
        b = a.roll(24, dims=1)
        self.assertEqual(a.square().mean(), b.square().mean())
        self.assertGreater(n.spread_penalty(a, w), n.spread_penalty(b, w))
        self.assertTrue(torch.isfinite(n.pair_weights(past * 10000)).all())

    def test_fit_and_future_isolation(self):
        rng = np.random.default_rng(108)
        x = rng.normal(100, 50, size=(28, 7, 96))
        y = rng.normal(100, 50, size=(28, 96))
        future = rng.normal(100, 50, size=(3, 7, 96))
        changed = future.copy()
        changed[1:] += 1e4
        forecasts = {}
        for kind in ("DNN", "Spread", "NHITS"):
            p = n.train(x, y, kind, 0, 19)
            a = p(future)
            self.assertEqual(a.shape, (3, 96))
            np.testing.assert_array_equal(a[:1], p(changed)[:1])
            np.testing.assert_array_equal(a, n.fit_predict(x, y, future, kind, 0, 19))
            np.testing.assert_allclose(p(future[:1]), a[:1], rtol=2e-6, atol=1e-4)
            forecasts[kind] = a
        self.assertFalse(np.array_equal(forecasts["Spread"], forecasts["DNN"]))

    def test_reject_incomplete_targets(self):
        x = np.zeros((2, 7, 96))
        y = np.zeros((2, 96))
        y[0, 13] = np.nan
        with self.assertRaises(ValueError):
            n.train(x, y, "NHITS", 1, 21)
        with self.assertRaises(ValueError):
            n.train(x, y[:, :92], "DNN", 0, 21)


if __name__ == "__main__":
    unittest.main(verbosity=2)
