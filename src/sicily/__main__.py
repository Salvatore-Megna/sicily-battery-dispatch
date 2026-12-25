"""Re-estimate the five historical strategies on an authorised local snapshot."""

import argparse
import json
from pathlib import Path

import numpy as np

from .dispatch import optimise, settle
from .forecast import historical, scores, select
from .prices import design, load_snapshot


def accounts(dates, observed, forecast):
    """Optimise once per delivery day and settle each schedule on observed prices."""
    totals = {"revenue": 0.0, "charging_cost": 0.0, "degradation": 0.0,
              "bought_mwh": 0.0, "sold_mwh": 0.0, "margin": 0.0, "negative_days": 0}
    daily = []
    for day in np.unique(dates):
        mask = dates == day
        moves = optimise(forecast[mask])
        account = settle(observed[mask], moves)
        for key, value in vars(account).items():
            totals[key] += value
        totals["margin"] += account.margin
        totals["negative_days"] += int(account.margin < -1e-8)
        daily.append(account.margin)
    return totals, np.array(daily)


def evaluate(data):
    chosen, validation = select(data)
    dates, observed, forecasts = historical(data, chosen)
    bound, daily_bound = accounts(dates, observed, observed)
    results = {}
    for name, curve in forecasts.items():
        total, daily = accounts(dates, observed, curve)
        if np.any(daily > daily_bound + 1e-6):
            raise ArithmeticError("A schedule exceeded the perfect-foresight bound.")
        results[name] = {**scores(observed, curve), **total}
    difference = results["ridge"]["margin"] - results["day"]["margin"]
    return {
        "validation": validation,
        "selected": {name: parameter for name, (_, parameter) in chosen.items()},
        "excluded": [d.isoformat() for d in data.excluded],
        "historical_days": len(np.unique(dates)),
        "historical_intervals": len(dates),
        "historical": results,
        "perfect_foresight_margin_eur": bound["margin"],
        "ridge_minus_previous_day_eur": difference,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Local Energy-Charts Sicily price JSON")
    parser.add_argument("--confirm-authorised", action="store_true", required=True,
                        help="Confirm that you have permission to process this snapshot locally.")
    args = parser.parse_args()
    result = evaluate(design(load_snapshot(args.snapshot)))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
