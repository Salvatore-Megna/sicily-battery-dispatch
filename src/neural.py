"""CPU profile forecasts. The caller supplies only available lags and past targets.

Shapes: x, xp [days, 7, 96] from D-7 to D-1. y [days, 96]. No I/O.
"""
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


CONFIGS = ((32, 0.10, 48), (64, 0.20, 72))  # width, dropout, epochs
ETA, WEAR, TEMP, AUX = 0.95, 4.0, 20.0, 0.5


def _mlp(n, width, second, nout, prob):
    return nn.Sequential(
        nn.Linear(n, width), nn.ReLU(), nn.Dropout(prob),
        nn.Linear(width, second), nn.ReLU(), nn.Dropout(prob),
        nn.Linear(second, nout)
    )


def _linear(knots, size):
    if knots.shape[-1] == size:
        return knots
    return F.interpolate(knots[:, None], size=size, mode="linear", align_corners=True)[:, 0]


class CompactNHITS(nn.Module):
    """Three coarse-to-fine residual blocks, no unused final backcast head."""
    rates = (16, 4, 1)

    def __init__(self, width, prob):
        super().__init__()
        self.blocks = nn.ModuleList([
            _mlp(672 // rate, width, width,
                 (672 // rate if rate > 1 else 0) + 96 // rate, prob)
            for rate in self.rates])

    def forward(self, history):
        resid = history
        out = 0.0
        for rate, block in zip(self.rates, self.blocks):
            pooled = resid.reshape(len(resid), -1, rate).mean(2) if rate > 1 else resid
            knots = block(pooled)
            h = 96 // rate
            out = out + _linear(knots[:, :h], 96)
            if rate > 1:
                resid = resid - _linear(knots[:, h:], 672)
        return out


def pair_weights(last):
    """Rows buy window i, columns sell window j. Only D-1; no target ranking."""
    p = last.reshape(-1, 12, 8).mean(2)
    logits = (ETA * (p[:, None, :] - WEAR) - p[:, :, None] / ETA) / TEMP
    logits = logits + F.logsigmoid(logits)
    logits = logits.masked_fill(torch.eye(12, dtype=torch.bool), -torch.inf)
    return torch.softmax(logits.flatten(1), dim=1).reshape_as(logits)


def spread_penalty(errors, weights):
    """Mean squared net spread error of normalized prices over weighted pairs."""
    e = errors.reshape(-1, 12, 8).mean(2)
    spread_error = ETA * e[:, None, :] - e[:, :, None] / ETA
    return (weights * spread_error.square()).sum((1, 2)).mean()


def _features(x, scale):
    centered = (x - x[:, -1:, :].mean(2, keepdims=True)) / scale
    baseline = 0.6 * x[:, -1] + 0.4 * x[:, 0]
    return torch.tensor(centered.reshape(len(x), 672), dtype=torch.float32), baseline


def train(x, y, kind, config, seed):
    """Return a callable which accepts one or more lag rows after the fit."""
    x, y = (np.asarray(a, dtype=np.float64) for a in (x, y))
    if (x.ndim != 3 or x.shape[1:] != (7, 96) or not len(x)
            or y.shape != (len(x), 96) or any(not np.isfinite(a).all() for a in (x, y))):
        raise ValueError("Require finite [n,7,96] lags and past [n,96] targets")
    if kind not in ("DNN", "Spread", "NHITS") or config not in (0, 1):
        raise ValueError("Unregistered model or budget")
    width, prob, epochs = CONFIGS[config]
    scale = max(float(y.std()), 1.0)
    xt, base = _features(x, scale)
    target = torch.tensor((y - base) / scale, dtype=torch.float32)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(int(seed))
        model = (CompactNHITS(width, prob) if kind == "NHITS"
                 else _mlp(672, width, width // 2, 96, prob))
        opt = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=0.01,
                                betas=(0.9, 0.999), eps=1e-8, foreach=False)
        if kind == "Spread":
            w = pair_weights(torch.tensor(x[:, -1], dtype=torch.float32))
        for _ in range(epochs):
            opt.zero_grad(set_to_none=True)
            err = model(xt) - target
            loss = err.square().mean()
            if kind == "Spread":
                loss = loss + AUX * spread_penalty(err, w)
            loss.backward()
            opt.step()
        model.eval()
        model.zero_grad(set_to_none=True)

    def predict(xp):
        xp = np.asarray(xp, dtype=np.float64)
        if xp.ndim != 3 or xp.shape[1:] != (7, 96) or not len(xp) or not np.isfinite(xp).all():
            raise ValueError("Require finite [n,7,96] lags at prediction time")
        with torch.no_grad():
            xx, lag = _features(xp, scale)
            pred = lag + scale * model(xx).numpy().astype(np.float64)
        if not np.isfinite(pred).all():
            raise FloatingPointError("Non-finite neural output")
        return pred

    return predict


def fit_predict(x, y, xp, kind, config, seed):
    """One deterministic CPU fit. Application uses the original training scale."""
    return train(x, y, kind, config, seed)(xp)
