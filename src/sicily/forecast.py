"""Initial validation and rolling historical forecasts on a common delivery grid."""

from datetime import timedelta

import numpy as np

from .prices import Design, HISTORY, START, STOP, VALIDATION


def fit_ridge(x, y, penalty):
    """Minimise average squared error plus penalty times squared standardised slopes."""
    centre, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1
    z = (x - centre) / scale
    intercept = y.mean()
    system = z.T @ z + len(y) * penalty * np.eye(x.shape[1])
    slopes = np.linalg.solve(system, z.T @ (y - intercept))

    def predict(rows):
        return intercept + ((rows - centre) / scale) @ slopes

    return predict


def fit_boost(x, y, iterations, rate=0.12, min_leaf=30):
    """Fit one split per stage at a training decile with at least min_leaf rows per side."""
    n = len(y)
    mean = y.mean()
    residual = y - mean
    trees, bins = [], []
    for j in range(x.shape[1]):
        cuts = np.unique(np.sort(x[:, j])[np.arange(1, 10) * n // 10])
        indices = np.searchsorted(cuts, x[:, j], side="left")
        counts = np.bincount(indices, minlength=len(cuts) + 1)
        bins.append((j, cuts, indices, np.cumsum(counts)[:-1]))

    for _ in range(iterations):
        total = residual.sum()
        best_gain = -np.inf
        best = None
        for j, cuts, indices, left_n in bins:
            weights = np.bincount(indices, weights=residual, minlength=len(cuts) + 1)
            left = np.cumsum(weights)[:-1]
            right_n = n - left_n
            valid = (left_n >= min_leaf) & (right_n >= min_leaf)
            gain = np.full(len(cuts), -np.inf)
            gain[valid] = (left[valid] ** 2 / left_n[valid]
                           + (total - left[valid]) ** 2 / right_n[valid])
            k = int(np.argmax(gain))
            if gain[k] > best_gain:
                best_gain = gain[k]
                best = (j, cuts[k], rate * left[k] / left_n[k],
                        rate * (total - left[k]) / right_n[k])
        if best is None:
            break
        j, cut, low, high = best
        residual -= np.where(x[:, j] <= cut, low, high)
        trees.append(best)

    def predict(rows):
        out = np.full(len(rows), mean)
        for j, cut, low, high in trees:
            out += np.where(rows[:, j] <= cut, low, high)
        return out

    return predict


def rolling(data: Design, start, stop, candidates):
    """Refit at fixed calendar origins. Earlier test labels can enter later fits."""
    origin = start
    forecasts = {key: [] for key in candidates}
    while origin < stop:
        window_start = max(START + timedelta(days=7), origin - timedelta(days=365))
        next_origin = min(origin + timedelta(days=28), stop)
        train = (data.dates >= window_start) & (data.dates < origin)
        block = (data.dates >= origin) & (data.dates < next_origin)
        if train.sum() < 60 or not block.any():
            raise ValueError(f"Insufficient data at the {origin} refit.")
        x, y = data.x[train], data.y[train]
        for name, (fit, parameter) in candidates.items():
            forecasts[name].append(fit(x, y, parameter)(data.x[block]))
        origin = next_origin
    return {key: np.concatenate(parts) for key, parts in forecasts.items()}


def scores(observed, forecast):
    errors = observed - forecast
    return {"mae": float(np.abs(errors).mean()), "rmse": float(np.sqrt((errors ** 2).mean()))}


def select(data: Design):
    """Select within each family solely on April to June MAE."""
    candidates = {
        "ridge_0.01": (fit_ridge, 0.01),
        "ridge_0.1": (fit_ridge, 0.1),
        "boost_50": (fit_boost, 50),
        "boost_100": (fit_boost, 100),
    }
    validation = rolling(data, VALIDATION, HISTORY, candidates)
    actual = data.y[(data.dates >= VALIDATION) & (data.dates < HISTORY)]
    metrics = {k: scores(actual, v) for k, v in validation.items()}
    chosen = {}
    for family in ("ridge", "boost"):
        names = [name for name in candidates if name.startswith(family)]
        winner = min(names, key=lambda k: metrics[k]["mae"])
        chosen[family] = candidates[winner]
    return chosen, metrics


def historical(data: Design, chosen):
    estimates = rolling(data, HISTORY, STOP, chosen)
    keep = (data.dates >= HISTORY) & (data.dates < STOP)
    dates = data.dates[keep]
    day, week = data.x[keep, 0], data.x[keep, 3]
    use_day = [1 <= d.weekday() <= 4 for d in dates]
    estimates.update(day=day, week=week, calendar=np.where(use_day, day, week))
    return dates, data.y[keep], estimates
