"""Prior-only Bitcoin symmetric versus asymmetric variance diagnostic."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.signal import lfilter

from .reality_check import stationary_indices

BASE = Path(__file__).resolve().parents[1] / "research/replication_first"
INPUT = BASE / "p119_audit/coinmetrics_btc_2011_2018.json"
DIGEST = "d2c805f40c645f840587e5d04351053d6c9a32444dd575a4771527b70c79f070"


def variance(params, returns):
    omega, beta, positive, negative = params
    initial = omega / (1 - beta - (positive + negative) / 2)
    shocks = np.where(returns[:-1] >= 0, positive, negative) * returns[:-1] ** 2
    return lfilter([1.], [1., -beta], np.r_[initial, omega + shocks])


def fit(returns, asymmetric):
    level = returns.var()

    def unpack(p):
        return np.r_[p, p[-1]] if not asymmetric else p

    def objective(p):
        params = unpack(p)
        if params[1] + params[2:].mean() >= 1:
            return 1e12
        h = variance(params, returns)
        return np.mean(np.log(h) + returns ** 2 / h)

    starts = [(.05, .85, .07, .03), (.10, .70, .15, .15), (.02, .90, .04, .08)]
    attempts = []
    for omega, beta, pos, neg in starts:
        x = [omega * level, beta, pos, neg] if asymmetric else [omega * level, beta, (pos + neg) / 2]
        outcome = minimize(objective, x, method="SLSQP",
                           bounds=[(1e-8, None)] + [(0, None)] * (len(x) - 1),
                           constraints=[{"type": "ineq", "fun": lambda p: .999 - p[1] - unpack(p)[2:].mean()}],
                           options={"ftol": 1e-10, "maxiter": 400})
        attempts.append(outcome)
    good = [o for o in attempts if o.success and o.x[1] + unpack(o.x)[2:].mean() <= .99900001
            and np.isfinite(o.fun)]
    if not good:
        raise ValueError("All variance fits failed")
    best = min(good, key=lambda o: o.fun)
    return unpack(best.x), len(good)


def evaluate():
    raw = INPUT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected price fingerprint")
    frame = pd.DataFrame(json.loads(raw))
    dates = pd.DatetimeIndex(pd.to_datetime(frame.time, utc=True)).tz_localize(None)
    expected = pd.date_range("2011-01-01", "2018-05-31")
    prices = frame.PriceUSD.astype(float).to_numpy()
    if not dates.equals(expected) or not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError("Invalid BTC index coverage")
    returns = 100 * np.diff(np.log(prices))
    quarters = dates[1:].to_period("Q")
    fits, losses = [], []
    for quarter in pd.period_range("2016Q1", "2018Q2", freq="Q"):
        indices = np.flatnonzero(quarters == quarter)
        start, end = indices[0], indices[-1] + 1
        row = {"quarter": str(quarter), "train_days": int(start)}
        forecasts = []
        for name, asymmetric in (("symmetric", False), ("asymmetric", True)):
            params, converged = fit(returns[:start], asymmetric)
            h = variance(params, returns[:end])[start:end]
            forecasts.append(np.log(h) + returns[start:end] ** 2 / h)
            row[name] = {"parameters": params.tolist(), "converged_starts": converged,
                         "persistence": float(params[1] + params[2:].mean()),
                         "positive_minus_negative": float(params[2] - params[3])}
        fits.append(row)
        losses.append(np.column_stack(forecasts))
    scores = np.concatenate(losses)
    reduction = scores[:, 0] - scores[:, 1]
    idx = stationary_indices(len(scores), 10000, 1 / 21, np.random.default_rng(420))
    lo, hi = np.quantile(reduction[idx].mean(axis=1), [.025, .975]).tolist()
    gain = float(reduction.mean())
    return {"test_days": len(scores), "symmetric_loss": float(scores[:, 0].mean()),
            "asymmetric_loss": float(scores[:, 1].mean()), "loss_reduction": gain,
            "interval": [lo, hi], "advance": gain >= .01 and lo > 0, "fits": fits}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
