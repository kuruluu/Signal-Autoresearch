"""Exploratory GLD forecast using deliberately delayed revised rate history."""
import json

import numpy as np
import pandas as pd

from .gold_real_rates import INPUTS, read
from .reality_check import stationary_indices


def evaluate():
    prices, real, breakeven = [read(path, *spec) for path, spec in INPUTS.items()]
    raw = pd.read_csv(next(iter(INPUTS)), index_col=0, parse_dates=True)
    if not raw.index.equals(prices.index) or not np.isfinite(raw.open).all():
        raise ValueError("Unexpected opening price alignment")
    if (raw[["open", "close"]] <= 0).any().any():
        raise ValueError("Nonpositive trade proxy")
    rates = pd.concat([real, breakeven], axis=1, join="inner").diff().dropna()
    # For each scored session, select only rate dates strictly before its previous session.
    position = rates.index.searchsorted(prices.index[:-1], side="left") - 1
    if (position < 0).any() or not (rates.index[position] < prices.index[:-1]).all():
        raise ValueError("Rate observation timing failed")
    features = np.column_stack([np.ones(len(position)), rates.iloc[position].to_numpy()])
    target = np.log(raw.close / raw.open).iloc[1:].to_numpy()
    eligible = np.flatnonzero(prices.index[1:] >= pd.Timestamp("2021-02-16"))
    scores = []
    for i in eligible:
        actual = target[i]
        history = target[:i]
        beta = np.linalg.lstsq(features[:i], history, rcond=None)[0]
        scores.append([(actual - history.mean()) ** 2, (actual - features[i] @ beta) ** 2])
    errors = np.asarray(scores)
    baseline, strategy = errors.mean(axis=0)
    improvement = errors[:, 0] - errors[:, 1]
    idx = stationary_indices(len(improvement), 5000, 1 / 21, np.random.default_rng(388))
    lo, hi = np.quantile(improvement[idx].mean(axis=1), [.025, .975]).tolist()
    r2 = float(1 - strategy / baseline)
    return {"sessions": len(eligible), "mean_mse": float(baseline), "model_mse": float(strategy),
            "r_squared_oos": r2, "mean_loss_reduction": float(improvement.mean()),
            "loss_reduction_interval": [lo, hi], "advance": r2 >= .0025 and lo > 0}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
