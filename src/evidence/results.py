"""Reconcile the two simulation periods using only the embedded results.

All daily amounts are in EUR. The calendar resampling unit is a delivery day.
The earnings of a candidate are always compared to the same day's benchmark.
"""
from dataclasses import dataclass
from datetime import date, timedelta
from html.parser import HTMLParser
import json
from math import ceil, fsum, isclose
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
START = date(2026, 7, 1)
APRIL = date(2026, 4, 1)
EXCLUDED = {date(2026, 8, day) for day in (7, 8, 9, 10, 14)}
HISTORY = tuple(START + timedelta(days=i) for i in range(153))
VALID = tuple(d for d in HISTORY if d not in EXCLUDED)
DEVELOPMENT = tuple(APRIL + timedelta(days=i) for i in range(91))


class EmbeddedJSON(HTMLParser):
    """Read the four JSON payloads without executing the dashboard."""

    def __init__(self):
        super().__init__()
        self.blocks = {}
        self.key = None

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        if tag == "script" and info.get("type") == "application/json":
            self.key = info["id"]
            if self.key in self.blocks:
                raise ValueError(f"Duplicate block {self.key}")
            self.blocks[self.key] = ""

    def handle_data(self, text):
        if self.key:
            self.blocks[self.key] += text

    def handle_endtag(self, tag):
        if tag == "script":
            self.key = None


def load(lang="it"):
    parser = EmbeddedJSON()
    parser.feed((ROOT / "docs" / lang / "index.html").read_text(encoding="utf-8"))
    parser.close()
    keys = ("baseData", "studyData", "extraData", "simultaneous")
    return tuple(json.loads(parser.blocks[key]) for key in keys)


def reconcile(a, b, label):
    if not isclose(a, b, rel_tol=0, abs_tol=1e-6):
        raise ValueError(f"{label} differs: {a} versus {b}")


@dataclass(frozen=True)
class Account:
    sales: float
    purchases: float
    wear: float
    margin: float

    def __post_init__(self):
        reconcile(self.sales - self.purchases - self.wear, self.margin, "Margin")


def base_days(base):
    """Only the fixed 10 MWh / 5 MW case belongs in the README chart."""
    case = base["s"]["base"]
    cfg = case["settings"]
    if tuple(cfg[k] for k in ("capacity", "power", "levels", "wear")) != (10, 5, 40, 4):
        raise ValueError("Unexpected battery settings")
    pairs = [(date.fromisoformat(d), Account(*r), Account(*b)) for d, r, b in case["pairs"]]
    if tuple(d for d, _, _ in pairs) != VALID:
        raise ValueError("Duplicate, missing, out-of-order or out-of-period delivery date")
    return pairs


def bounds(calendar, seed, family=1):
    """Paired circular seven-day blocks. Keep missing days in their calendar slots."""
    x = np.asarray(calendar, dtype=float)
    n = np.isfinite(x).sum()
    if x.ndim != 1 or n == 0 or np.isinf(x).any() or family < 1:
        raise ValueError("Expected a non-empty calendar of paired differences")
    rng = np.random.default_rng(seed)
    estimates = np.empty(20_000)
    for group in estimates.reshape(-1, 500):
        starts = rng.integers(len(x), size=(len(group), ceil(len(x) / 7)))
        idx = (starts[:, :, None] + np.arange(7)) % len(x)
        draws = x[idx.reshape(len(group), -1)[:, :len(x)]]
        if not np.isfinite(draws).any(axis=1).all():
            raise ValueError("No valid pair in a resampled calendar")
        # A draw can have a different count of valid pairs. Target the original n.
        group[:] = np.nanmean(draws, axis=1) * n
    tail = 0.025 / family
    return np.quantile(estimates, [0.025, 0.975, tail, 1 - tail])


def historical(base, study):
    pairs = base_days(base)
    gaps = {day: r.margin - b.margin for day, r, b in pairs}
    curve = [gaps.get(d, np.nan) for d in HISTORY]
    revenue = fsum(r.sales - b.sales for _, r, b in pairs)
    savings = fsum(b.purchases - r.purchases for _, r, b in pairs)
    wear = fsum(b.wear - r.wear for _, r, b in pairs)
    gain = fsum(gaps.values())
    reconcile(gain, revenue + savings + wear, "Historical decomposition")

    ledger = {}
    for metrics, amounts in zip(base["h"], study["ledger"], strict=True):
        name, mae, rmse, losses, net = metrics
        sales, purchases, cost, sold, cycles = amounts
        ledger[name] = Account(sales, purchases, cost, net), mae, sold
        reconcile(cost, 4 * sold, name)
    ridge, day = ledger["Ridge"], ledger["D−1"]
    for row, idx in ((ridge, 1), (day, 2)):
        for field in ("sales", "purchases", "wear", "margin"):
            reconcile(fsum(getattr(p[idx], field) for p in pairs), getattr(row[0], field), field)
    gb, week = ledger["Gradient Boosting"], ledger["D−7"]
    return {
        "days": len(pairs), "ridge_eur": ridge[0].margin, "d1_eur": day[0].margin,
        "ridge_mwh": ridge[2], "d1_mwh": day[2],
        "extra_revenue_eur": revenue, "charging_savings_eur": savings,
        "wear_savings_eur": wear, "margin_gain_eur": gain,
        "charging_share_pct": 100 * savings / gain,
        "ci95_eur": bounds(curve, 20261217)[:2].tolist(),
        "boost_vs_week_mae_pct": 100 * (gb[1] / week[1] - 1),
        "boost_vs_week_eur": gb[0].margin - week[0].margin,
    }


def development(base, study, extra):
    """The corrector has daily pairs. The other models have summary estimates."""
    rows = base["d"]
    if tuple(date.fromisoformat(row[0]) for row in rows) != DEVELOPMENT:
        raise ValueError("Expected exactly the 91 development dates")
    ridge_mae, corrected_mae, _, _, ridge, corrected = np.asarray(
        [row[1:] for row in rows], dtype=float
    ).T
    delta = corrected - ridge
    improved = corrected_mae < ridge_mae
    intervals = bounds(delta, 441907, family=10)
    threshold = max(len(rows) * 10, 0.01 * abs(ridge.sum()))
    candidates = {name: gain for name, mae, gain, low, high in base["c"]}
    candidates.update({k: v[1] for k, v in study["tests"].items()})
    reconcile(delta.sum(), candidates["Correttore neurale"], "Neural corrector")
    reconcile(extra["programmi"][-1], candidates["Spread"], "Spread vs Ridge")
    return {
        "days": len(rows), "comparisons": len(candidates),
        "corrector_mae_pct": 100 * (corrected_mae.mean() / ridge_mae.mean() - 1),
        "corrector_eur": float(delta.sum()), "ci95_eur": intervals[:2].tolist(),
        "simultaneous95_eur": intervals[2:].tolist(), "threshold_eur": float(threshold),
        "lower_mae_days": int(improved.sum()),
        "lower_mae_and_lower_margin_days": int((improved & (delta < -1e-6)).sum()),
        "spread_vs_ridge_eur": candidates["Spread"],
        "spread_vs_dnn_eur": extra["simultanei"]["DNN"][0],
    }
