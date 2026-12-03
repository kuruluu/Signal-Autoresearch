"""Cash-settled replay of the registered SPY reversal rule and its rotations."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def compare(group, signal, years, rate):
    offsets = np.arange(len(group))
    cash = np.full(len(group), 10000.)
    pending = np.zeros((4, len(group)))
    peak, drawdown, trades = 10000., 0., 0
    for i, (date, opening, closing) in enumerate(zip(group.index, group.o, group.c)):
        bucket = i % 4
        cash += pending[bucket]
        pending[bucket] = 0
        enabled = signal[(i - offsets) % len(group)]
        quantity = np.floor(cash / (opening * (1 + rate))) * enabled
        cash -= quantity * opening * (1 + rate)
        lag = 3 if date < pd.Timestamp("2017-09-05") else 2
        pending[(i + lag) % 4] += quantity * closing * (1 - rate)
        equity = cash + pending.sum(axis=0)
        trades += int(quantity[0] > 0)
        peak = max(peak, equity[0])
        drawdown = max(drawdown, 1 - equity[0] / peak)
    cagr = (equity / 10000) ** (1 / years) - 1
    return dict(trades=trades, signals=int(signal.sum()), cagr=float(cagr[0]),
                median_rotation=float(np.median(cagr[1:])),
                rotation_percentile=float(np.mean(cagr[0] > cagr[1:])),
                drawdown=float(drawdown))


def main():
    root = Path(__file__).resolve().parents[1]
    out = root / "research/replication_first/spy_down_day_settlement_001"
    registration = json.loads((out / "registration.json").read_text())
    raw = (root / "research/data/spy_down_day_001_sip.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != registration["input_sha256"]:
        raise ValueError("Unregistered source")
    bars = pd.DataFrame(json.loads(raw))
    bars.index = pd.to_datetime(bars.t.str[:10])
    signal = (bars.c / bars.o - 1).shift(1).le(-.01)
    result = {}
    for first, last in [("2016-01-01", "2019-12-31"), ("2020-01-01", "2023-12-29")]:
        sample = bars.iloc[1:].loc[first:last]
        years = (pd.Timestamp(last) - pd.Timestamp(first)).days / 365.25
        result[first] = {str(cost): compare(sample, signal.loc[sample.index].to_numpy(), years, cost / 10000)
                         for cost in (5, 15)}
    later = result["2020-01-01"]["5"]
    result["primary_gate"] = later["cagr"] - later["median_rotation"] >= .01 and later["rotation_percentile"] > .95
    with (out / "results.json").open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
