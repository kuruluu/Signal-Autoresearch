"""Test whether prior stock–bond correlation improves next-session forecasts."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/cross_asset_regime_audit"


def features(spy, ief):
    x = np.log(spy.adj_close).diff()
    y = np.log(ief.adj_close).diff()
    corr = x.rolling(252).corr(y).shift()
    return pd.DataFrame({"x": x.shift(), "corr": corr,
                         "target": np.log(ief.adj_close / ief.adj_open)}).dropna()


def evaluate():
    manifest = json.loads((BASE / "quality_summary.json").read_text())
    prices = []
    for ticker in ("SPY", "IEF"):
        path = ROOT / "research/data" / f"{ticker}.csv"
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest[ticker]["sha256"]:
            raise ValueError(f"Unexpected source fingerprint: {ticker}")
        prices.append(pd.read_csv(path, index_col="date", parse_dates=True))
    if not prices[0].index.equals(prices[1].index):
        raise ValueError("ETF trading calendars differ")
    frame = features(*prices)
    start = int(frame.index.searchsorted("2016-01-01"))
    design = np.column_stack([np.ones(len(frame)), frame.x])
    target = frame.target.to_numpy()
    regime = (frame["corr"] >= 0).to_numpy()
    train = np.bincount(regime[:start], minlength=2)
    if min(train) < 60 or len(frame) - start != 2012:
        raise ValueError(f"Insufficient registered coverage: {train.tolist()}")
    errors = []
    for i in range(start, len(frame)):
        x, y = design[:i], target[:i]
        match = regime[:i] == regime[i]
        pooled = design[i] @ np.linalg.lstsq(x, y, rcond=None)[0]
        conditioned = design[i] @ np.linalg.lstsq(x[match], y[match], rcond=None)[0]
        errors.append([(target[i] - pooled)**2, (target[i] - conditioned)**2])
    errors = np.asarray(errors)
    pooled, conditioned = errors.mean(axis=0)
    delta = errors[:, 0] - errors[:, 1]
    idx = stationary_indices(len(delta), 5000, 1 / 21, np.random.default_rng(434))
    lo, hi = np.quantile(delta[idx].mean(axis=1), [.025, .975]).tolist()
    relative = float(1 - conditioned / pooled)
    return {"initial_training_regime_counts": train.tolist(),
            "test_regime_counts": np.bincount(regime[start:], minlength=2).tolist(),
            "pooled_mse": float(pooled), "regime_mse": float(conditioned),
            "relative_reduction": relative, "paired_interval": [lo, hi],
            "advance": relative >= .0025 and lo > 0}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
