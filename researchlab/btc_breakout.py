"""Registered delayed 50-day BTC breakout index replay."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/btc_breakout_audit"
SOURCE = ROOT / "research/data/btc_breakout_coinmetrics_2011_2018.json"
DIGEST = "258bb2c984f166dd1f4f7b922a4df91b71bb2dad0ef1063d51a3556e493414d8"


def exposures(prices, lookback=50):
    trailing = pd.Series(prices).shift(1).rolling(lookback).max().to_numpy()
    return prices[lookback:-2] > trailing[lookback:-2]


def replay(active, moves, fee):
    change = active.astype(int) - np.r_[0, active[:-1].astype(int)]
    charge = np.ones(len(active))
    charge[change > 0] = 1 / (1 + fee)
    charge[change < 0] = 1 - fee
    returns = charge * np.where(active, moves, 1) - 1
    equity = np.r_[1., np.cumprod(1 + returns)]
    drawdown = float((1 - equity / np.maximum.accumulate(equity)).max())
    return returns, {
        "cagr": float(equity[-1] ** (365.25 / len(returns)) - 1),
        "max_drawdown": drawdown,
        "drawdown_within": {str(tier): drawdown <= tier for tier in (.5, .3, .2)},
        "ending_equity": float(10000 * equity[-1]),
        "fills": int(np.count_nonzero(change)),
        "exposure": float(active.mean()),
    }


def sharpe(values):
    std = values.std(axis=-2, ddof=1)
    return np.divide(np.sqrt(365.25) * values.mean(axis=-2), std,
                     out=np.full_like(std, np.nan), where=std > 0)


def evaluate():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected BTC source fingerprint")
    rows = json.loads(raw)
    dates = pd.DatetimeIndex(pd.to_datetime([row["time"] for row in rows], utc=True))
    if not dates.equals(pd.date_range("2011-01-01", "2018-12-31", tz="UTC")):
        raise ValueError("Unexpected date coverage")
    prices = np.array([float(row["PriceUSD"]) for row in rows])
    if not np.isfinite(prices).all() or (prices <= 0).any():
        raise ValueError("Invalid BTC index prices")
    active = exposures(prices)
    moves = prices[52:] / prices[51:-1]
    results = {}
    for bps in (10, 25):
        strategy, stats = replay(active, moves, bps / 10000)
        benchmark, control = replay(np.ones_like(active), moves, bps / 10000)
        panel = np.column_stack((strategy, benchmark))
        s, b = sharpe(panel).tolist()
        results[str(bps)] = {"strategy": stats, "buyhold": control,
                             "strategy_sharpe": s, "benchmark_sharpe": b, "sharpe_gap": s-b}
    rng = np.random.default_rng(426)
    gaps = []
    for _ in range(10):
        indices = stationary_indices(len(active), 1000, 1 / 21, rng)
        scores = sharpe(panel[indices])
        gaps.extend(scores[:, 0] - scores[:, 1])
    if not np.isfinite(gaps).all():
        raise ValueError("Undefined Sharpe in paired bootstrap")
    lo, hi = np.quantile(gaps, [.025,.975]).tolist()
    stress = results["25"]
    return {"scored_days": len(active), "first_fill": dates[51].date().isoformat(),
            "last_mark": dates[-1].date().isoformat(), "cost_bps": results,
            "stress_paired_sharpe_interval": [lo, hi],
            "advance": stress["strategy"]["cagr"] > 0 and stress["sharpe_gap"] >= .10 and lo > 0}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
