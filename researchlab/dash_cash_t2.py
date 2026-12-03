"""Replay the registered T+2 Dash for Cash mechanism diagnostic."""
import hashlib
import json

import exchange_calendars as xc
import numpy as np
import pandas as pd

from .dash_cash import DIGEST, INPUT, monthly_pairs
from .reality_check import stationary_indices


def evaluate():
    if hashlib.sha256(INPUT.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected historical input digest")
    returns = pd.read_csv(INPUT, index_col="date", parse_dates=["date"]).vwretd
    returns = returns.loc["2017-09-01":"2020-12-31"]
    calendar = xc.get_calendar("XNYS", start="2017-08-01", end="2021-01-31")
    sessions = calendar.sessions_in_range("2017-09-01", "2020-12-31").tz_localize(None)
    if not returns.index.equals(sessions) or not np.isfinite(returns).all():
        raise ValueError("Session or return validation failed")

    pairs = []
    for _, month in returns.groupby(returns.index.to_period("M")):
        if len(month) < 9:
            raise ValueError("Incomplete event window")
        values = month.to_numpy()
        pairs.append([np.prod(1 + values[-8:-3]) - 1, np.prod(1 + values[-3:]) - 1])
    pairs = np.asarray(pairs)
    if len(pairs) != 40:
        raise ValueError("Unexpected month count")
    idx = stationary_indices(40, 10000, 1 / 6, np.random.default_rng(376))
    draws = pairs[idx]
    centered = draws - draws.mean(axis=1, keepdims=True)
    scores = np.prod(centered, axis=2).sum(axis=1) / np.sqrt(
        np.prod(np.square(centered).sum(axis=1), axis=1)
    )
    lo, hi = np.quantile(scores, [.025, .975]).tolist()
    rho = float(np.corrcoef(pairs.T)[0, 1])
    return {
        "months": 40, "sessions": len(returns), "shifted_correlation": rho,
        "bootstrap_interval": [lo, hi],
        "unshifted_correlation": float(np.corrcoef(monthly_pairs(returns).T)[0, 1]),
        "advance": rho <= -.20 and hi < 0,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
