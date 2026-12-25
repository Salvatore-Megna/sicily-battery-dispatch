"""Nested Ridge selection from daily out-of-sample scores on the development calendar."""

import argparse
import csv
from datetime import date, timedelta
from math import fsum, isfinite, sqrt
from pathlib import Path


ORIGINS = tuple(date(2026, 4, 1) + timedelta(days=28 * i) for i in range(4))
# Iteration order breaks ties. Keys encode window, refit interval and log10(lambda).
GRID = {f"R_{w}_{r}_{k}": (w, r, k)
        for w in (365, 84) for r in (28, 7) for k in range(-8, 5)}
CRITERIA = {"R_value": "net", "R_lambda": "net", "R_mae": "mae", "R_rmse": "rmse"}


def inner_scores(rows, origin):
    """Pool only the 84 preceding days. Require full data as in the realised sample."""
    if origin not in ORIGINS:
        raise ValueError("Expected one of the four development origins.")
    days = [origin - timedelta(days=i) for i in range(84, 0, -1)]
    history = {key: {} for key in GRID}
    for row in rows:
        day = date.fromisoformat(row["date"])
        key = row["key"]
        if not days[0] <= day < origin or not key.startswith("R_"):
            continue
        if key not in GRID or day in history[key]:
            raise ValueError(f"Unknown or duplicate Ridge configuration on {day}: {key}")
        if "last_input" in row and date.fromisoformat(row["last_input"]) >= day:
            raise ValueError(f"Input date must precede delivery on {day}.")
        n = int(row["slots"])
        if n != (92 if day == date(2026, 3, 29) else 96):
            raise ValueError(f"Incomplete delivery day on {day}.")
        net, mae, mse = (float(row[field]) for field in ("net", "mae", "mse"))
        if not all(map(isfinite, (net, mae, mse))) or min(mae, mse) < 0:
            raise ValueError(f"Invalid metric on {day}.")
        history[key][day] = (n, net, n * mae, n * mse)

    scores = {}
    for key, records in history.items():
        if len(records) != len(days):
            raise ValueError(f"Expected 84 complete days for {key}.")
        slots, margin, absolute, squared = zip(*(records[d] for d in days))
        n = sum(slots)
        scores[key] = {"net": fsum(margin), "mae": fsum(absolute) / n,
                       "rmse": sqrt(fsum(squared) / n)}
    return scores


def choose(scores, rule):
    """Return both the initial winner and the choice after one possible extension."""
    metric = CRITERIA[rule]
    direction = -1 if metric == "net" else 1

    def best(lo, hi):
        eligible = (key for key, (w, r, k) in GRID.items()
                    if lo <= k <= hi and (rule != "R_lambda" or (w, r) == (365, 28)))
        return min(eligible, key=lambda key: direction * scores[key][metric])

    initial = best(-6, 2)
    edge = GRID[initial][2]
    selected = initial
    if edge == -6:
        selected = best(-8, 2)
    elif edge == 2:
        selected = best(-6, 4)
    return initial, selected


def decisions(rows):
    """Keep the chosen configuration for the next 28, 28, 28 or 7 days."""
    rows = tuple(rows)
    for origin in ORIGINS:
        scores = inner_scores(rows, origin)
        end = min(origin + timedelta(days=27), date(2026, 6, 30))
        for rule in CRITERIA:
            initial, selected = choose(scores, rule)
            yield origin, end, rule, initial, selected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Local CSV with date,slots,key,net,mae,mse")
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8-sig", newline="") as stream:
        result = list(decisions(csv.DictReader(stream)))
    print("first,last,rule,initial,selected")
    for row in result:
        print(*row, sep=",")
