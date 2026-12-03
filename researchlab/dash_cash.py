"""Historical partial replication of the Dash for Cash Table 2 US result."""
import hashlib
import json
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd

from .reality_check import stationary_indices

BASE = Path(__file__).resolve().parents[1] / "research/replication_first"
INPUT = BASE / "p24_inputs/author_daily_2021.csv"
DIGEST = "0fd863ed7fbd60ca8a256c6a8e2551ec9f721d47f91cf70a3d6c7ec0bed3ae74"


def monthly_pairs(returns):
    pairs = []
    for _, month in returns.groupby(returns.index.to_period("M")):
        if len(month) < 9:
            raise ValueError("Incomplete event window")
        values = month.to_numpy()
        pairs.append([np.prod(1 + values[-9:-4]) - 1, np.prod(1 + values[-4:-1]) - 1])
    return np.array(pairs)


def evaluate():
    if hashlib.sha256(INPUT.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected historical input digest")
    column = pd.read_csv(INPUT, index_col="date", parse_dates=["date"])["vwretd"]
    returns = column.loc["1995-07-01":"2013-12-31"]
    sessions = xc.get_calendar("XNYS", start="1995-06-01", end="2014-01-31").sessions_in_range(
        "1995-07-01", "2013-12-31"
    ).tz_localize(None)
    if not returns.index.equals(sessions) or not np.isfinite(returns).all():
        difference = returns.index.symmetric_difference(sessions).strftime("%Y-%m-%d").tolist()
        raise ValueError(f"Session mismatch or nonfinite returns: {difference}")
    pairs = monthly_pairs(returns)
    if len(pairs) != 222:
        raise ValueError("Unexpected number of monthly pairs")
    score = float(np.corrcoef(pairs.T)[0, 1])
    indices = stationary_indices(len(pairs), 10000, 1 / 12, np.random.default_rng(374))
    draws = pairs[indices]
    centered = draws - draws.mean(axis=1, keepdims=True)
    correlation = np.prod(centered, axis=2).sum(axis=1) / np.sqrt(
        np.prod(np.square(centered).sum(axis=1), axis=1)
    )
    lo, hi = np.quantile(correlation, [.025, .975]).tolist()
    return {
        "months": len(pairs), "sessions": len(returns), "correlation": score,
        "published_correlation": -.39, "bootstrap_interval": [lo, hi],
        "partial_replication_pass": abs(score + .39) <= .05 and hi < 0,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
