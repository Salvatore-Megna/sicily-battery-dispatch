"""Local snapshot validation and delivery-day feature engineering."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np


ROME = ZoneInfo("Europe/Rome")
START = date(2025, 10, 1)
VALIDATION = date(2026, 4, 1)
HISTORY = date(2026, 7, 1)
STOP = date(2026, 12, 1)
LAGS = (1, 2, 3, 7)
CANONICAL = "b0773d6a0ef9702ab014c4f4fc8b391038f0011240e27e7d6f741889aa82d9ca"
TERMS = "21f9d803009efd46501697ce64308d81652d5f264112140e67fa9df07f513922"


def timestamps():
    """Quarter-hour starts in UTC seconds between two local midnights."""
    def midnight(day):
        return int(datetime.combine(day, datetime.min.time(), ROME).timestamp())

    return range(midnight(START), midnight(STOP), 900)


def load_snapshot(path: Path):
    """Check the approved historical format and reject revisions to the sample."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    terms = raw.get("license_info")
    if not isinstance(terms, str) or sha256(terms.encode()).hexdigest() != TERMS:
        raise ValueError("Unrecognised source terms. Review permissions before proceeding.")
    if raw.get("unit") != "EUR / MWh" or raw.get("deprecated") is not False:
        raise ValueError("Unexpected unit or endpoint status.")
    stamps, prices = raw["unix_seconds"], raw["price"]
    grid = timestamps()
    if not isinstance(prices, list) or not isinstance(stamps, list):
        raise ValueError("Expected timestamp and price arrays.")
    if len(stamps) != len(grid) or len(prices) != len(grid):
        raise ValueError("The full delivery grid is required.")
    digest = sha256()
    for expected, ts, price in zip(grid, stamps, prices):
        if type(ts) is not int or ts != expected:
            raise ValueError("Missing, duplicate or reordered timestamp.")
        cents = "NA"
        if price is not None:
            if type(price) not in (int, float) or not np.isfinite(price):
                raise ValueError("Expected prices in EUR/MWh or explicit nulls.")
            if abs(price * 100 - round(price * 100)) > 1e-7:
                raise ValueError("Unexpected price precision.")
            cents = str(round(price * 100))
        digest.update(f"{ts},{cents}\n".encode("ascii"))
    if digest.hexdigest() != CANONICAL:
        raise ValueError("The snapshot differs from the study sample.")
    return np.asarray(prices, dtype=float)


def holiday(day):
    """National holidays in the fixed October 2025 to November 2026 window."""
    fixed = {(1, 1), (1, 6), (4, 25), (5, 1), (6, 2), (8, 15), (11, 1),
             (12, 8), (12, 25), (12, 26)}
    special = {date(2026, 4, 5), date(2026, 4, 6), date(2026, 10, 4)}
    return int((day.month, day.day) in fixed or day in special)


def aligned_lag(profile, slot, occurrence):
    """Interpolate a missing spring clock slot only within a complete past day."""
    if slot in profile:
        values = profile[slot]
        return values[min(occurrence, len(values) - 1)]
    lo = max(k for k in profile if k < slot)
    hi = min(k for k in profile if k > slot)
    return profile[lo][-1] + (profile[hi][0] - profile[lo][-1]) * (slot - lo) / (hi - lo)


@dataclass(frozen=True)
class Design:
    dates: np.ndarray
    x: np.ndarray
    y: np.ndarray
    excluded: tuple[date, ...]


def design(prices):
    """Build 28 regressors without resampling the observed delivery intervals."""
    prices = np.asarray(prices, dtype=float)
    if prices.shape != (len(timestamps()),) or np.isinf(prices).any():
        raise ValueError("Expected the complete grid with NaN for missing observations.")
    groups = {}
    for ts, price in zip(timestamps(), prices):
        local = datetime.fromtimestamp(ts, ROME)
        slot = 4 * local.hour + local.minute // 15
        groups.setdefault(local.date(), []).append((slot, price))

    profiles, summaries = {}, {}
    for day, rows in groups.items():
        values = np.array([v for _, v in rows])
        if np.isnan(values).any():
            continue
        profiles[day] = {}
        for slot, price in rows:
            profiles[day].setdefault(slot, []).append(price)
        summaries[day] = (values.mean(), values.min(), values.max())

    dates, x, y, excluded = [], [], [], []
    for day, rows in groups.items():
        if (day - START).days < max(LAGS):
            continue
        past = [day - timedelta(days=k) for k in LAGS]
        if day not in profiles or any(d not in profiles for d in past):
            excluded.append(day)
            continue
        summary = [v for d in past for v in summaries[d]]
        weekday = [int(day.weekday() == j) for j in range(7)]
        seen = {}
        for slot, observed in rows:
            occurrence = seen.get(slot, 0)
            seen[slot] = occurrence + 1
            lag = [aligned_lag(profiles[d], slot, occurrence) for d in past]
            a = 2 * np.pi * slot / 96
            clock = [np.sin(a), np.cos(a), np.sin(2 * a), np.cos(2 * a)]
            x.append(lag + summary + clock + weekday + [holiday(day)])
            dates.append(day)
            y.append(observed)
    if not x:
        raise ValueError("No complete target days with complete lags.")
    return Design(np.array(dates), np.array(x), np.array(y), tuple(excluded))
