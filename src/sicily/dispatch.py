"""Optimise a daily schedule on forecasts, then value it on observed prices."""

from dataclasses import dataclass
from math import floor

import numpy as np


@dataclass(frozen=True)
class Battery:
    """AC power, DC energy, directional efficiencies and wear per AC MWh sold."""

    capacity_mwh: float = 10
    power_mw: float = 5
    charge_efficiency: float = 0.95
    discharge_efficiency: float = 0.95
    wear_eur_mwh: float = 4
    steps: int = 40

    def __post_init__(self):
        if type(self.steps) is not int or not 2 <= self.steps <= 120 or self.steps % 2:
            raise ValueError("An even grid between 2 and 120 steps is required.")
        if not np.isfinite(list(vars(self).values())).all():
            raise ValueError("Battery parameters must be finite.")
        if self.capacity_mwh <= 0 or self.power_mw <= 0 or self.wear_eur_mwh < 0:
            raise ValueError("Expected positive capacity and power and non-negative wear.")
        if not (0 < self.charge_efficiency <= 1 and 0 < self.discharge_efficiency <= 1):
            raise ValueError("Each directional efficiency must be in (0, 1].")

    @property
    def step_mwh(self):
        return self.capacity_mwh / self.steps

    @property
    def max_steps(self):
        """Effective charge and discharge limits per quarter hour, in DC steps."""
        limit = self.power_mw / 4
        up = floor((limit * self.charge_efficiency + 1e-9) / self.step_mwh)
        down = floor((limit / self.discharge_efficiency + 1e-9) / self.step_mwh)
        return min(up, self.steps), min(down, self.steps)


@dataclass(frozen=True)
class Account:
    revenue: float
    charging_cost: float
    degradation: float
    bought_mwh: float
    sold_mwh: float

    @property
    def margin(self):
        return self.revenue - self.charging_cost - self.degradation


def _curve(prices):
    p = np.asarray(prices, dtype=float)
    if p.ndim != 1 or not p.size or not np.isfinite(p).all():
        raise ValueError("Expected one finite price per interval.")
    return p


def settle(prices, actions, battery=Battery()):
    """Validate signed changes in stored DC steps and settle AC trades in euros."""
    p = _curve(prices)
    moves = np.asarray(actions)
    if moves.shape != p.shape or moves.dtype.kind != "i":
        raise ValueError("Provide one signed integer action per interval.")
    up, down = battery.max_steps
    if np.any(moves > up) or np.any(moves < -down):
        raise ValueError("AC power limit exceeded.")
    moves = moves.astype(np.int64)
    level = battery.steps // 2 + np.cumsum(moves)
    if level.min() < 0 or level.max() > battery.steps or level[-1] != battery.steps // 2:
        raise ValueError("Infeasible state of charge or terminal energy.")
    discharged = np.maximum(-moves, 0)
    if discharged.sum() > battery.steps:
        raise ValueError("Daily throughput exceeds one equivalent full cycle.")
    bought = np.maximum(moves, 0) * (battery.step_mwh / battery.charge_efficiency)
    sold = discharged * (battery.step_mwh * battery.discharge_efficiency)
    return Account(float(p @ sold), float(p @ bought), float(sold.sum() * battery.wear_eur_mwh),
                   float(bought.sum()), float(sold.sum()))


def optimise(forecast, battery=Battery()):
    """Return one signed integer grid move per interval. Positive means charging.

    V[b, s] is the best remaining margin with b DC steps left to discharge
    and s steps of stored energy. Only half-full terminal states are feasible.
    """
    p = _curve(forecast)
    n = battery.steps
    half = n // 2
    up, down = battery.max_steps
    unit_in = battery.step_mwh / battery.charge_efficiency
    unit_out = battery.step_mwh * battery.discharge_efficiency
    value = np.full((n + 1, n + 1), -np.inf)
    value[:, half] = 0
    policy = np.zeros((len(p), n + 1, n + 1), dtype=np.int16)

    for t in reversed(range(len(p))):
        # Idle wins ties, then the lowest reachable next state of charge.
        best = value.copy()
        sale = (p[t] - battery.wear_eur_mwh) * unit_out
        purchase = -p[t] * unit_in
        for d in range(down, 0, -1):
            # Selling d steps requires both b >= d and s >= d.
            offer = value[:-d, :-d] + sale * d
            improve = offer > best[d:, d:] + 1e-9
            np.copyto(best[d:, d:], offer, where=improve)
            np.copyto(policy[t, d:, d:], -d, where=improve)
        for d in range(1, up + 1):
            # Charging does not change the remaining discharge budget.
            offer = value[:, d:] + purchase * d
            improve = offer > best[:, :-d] + 1e-9
            np.copyto(best[:, :-d], offer, where=improve)
            np.copyto(policy[t, :, :-d], d, where=improve)
        value = best

    budget, state = n, half
    moves = np.empty(len(p), dtype=np.int16)
    for t in range(len(p)):
        step = int(policy[t, budget, state])
        moves[t] = step
        state += step
        budget -= max(-step, 0)
    if abs(settle(p, moves, battery).margin - value[n, half]) > 1e-6:
        raise ArithmeticError("Reconstructed schedule does not match the optimal value.")
    return moves
