"""P136 ETF transfer with strictly lagged features and expanding forecasts."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/p136_etf_audit"


def panel():
    meta = json.loads((BASE / "quality_summary.json").read_text())
    prices = {}
    for ticker in ("SPY", "EFA"):
        path = ROOT / "research/data" / f"{ticker}.csv"
        if hashlib.sha256(path.read_bytes()).hexdigest() != meta[ticker]["sha256"]:
            raise ValueError(f"Unexpected {ticker} digest")
        prices[ticker] = pd.read_csv(path, index_col="date", parse_dates=True)
    if not prices["SPY"].index.equals(prices["EFA"].index):
        raise ValueError("Differing ETF calendars")
    months = prices["SPY"].index.to_period("M")
    groups = prices["SPY"].adj_close.groupby(months)
    penultimate = groups.nth(-2)
    penultimate.index = penultimate.index.to_period("M")
    predictor = np.log(penultimate / groups.last().shift(1)).shift(1)
    target = np.log(prices["EFA"].adj_close.groupby(months).last()
                    / prices["EFA"].adj_open.groupby(months).first())
    pairs = pd.concat([predictor.rename("spy"), target.rename("efa")], axis=1).dropna()
    if not pairs.index.equals(pd.period_range("2007-03", "2023-12", freq="M")):
        raise ValueError("Unexpected predictor eligibility")
    return pairs


def evaluate():
    data = panel()
    start = data.index.get_loc(pd.Period("2014-01", freq="M"))
    if start != 82 or len(data) - start != 120:
        raise ValueError("Unexpected registered sample size")
    design = np.column_stack([np.ones(len(data)), data.spy])
    target = data.efa.to_numpy()
    errors = []
    for i in range(start, len(data)):
        y = target[:i]
        coefficients = np.linalg.lstsq(design[:i], y, rcond=None)[0]
        errors.append([(target[i] - y.mean()) ** 2,
                       (target[i] - design[i] @ coefficients) ** 2])
    errors = np.asarray(errors)
    baseline, model = errors.mean(axis=0)
    reduction = errors[:, 0] - errors[:, 1]
    idx = stationary_indices(len(errors), 10000, 1 / 12, np.random.default_rng(392))
    lo, hi = np.quantile(reduction[idx].mean(axis=1), [.025, .975]).tolist()
    r2 = float(1 - model / baseline)
    return {"test_months": len(errors), "initial_train_months": start, "r_squared_oos": r2,
            "mean_mse": float(baseline), "model_mse": float(model),
            "loss_reduction_interval": [lo, hi], "advance": r2 >= .01 and lo > 0}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
