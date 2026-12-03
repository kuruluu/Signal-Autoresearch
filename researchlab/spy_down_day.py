"""Registered SPY next-session reversal experiment using offline SIP bars."""
import hashlib
import json
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd


def compare(opens, closes, signal, years, rate):
    # Column zero is the observed signal. Other columns are calendar rotations.
    positions = np.arange(len(signal))
    equity = np.full(len(signal), 10000.)
    peak = 10000.
    drawdown = 0.
    trade_returns = []
    for i, (opening, closing) in enumerate(zip(opens, closes)):
        enabled = signal[(i - positions) % len(signal)]
        quantity = np.floor(equity / (opening * (1 + rate))) * enabled
        pnl = quantity * (closing * (1 - rate) - opening * (1 + rate))
        if enabled[0]:
            trade_returns.append(pnl[0] / equity[0])
        equity += pnl
        peak = max(peak, equity[0])
        drawdown = max(drawdown, 1 - equity[0] / peak)
    cagr = (equity / 10000) ** (1 / years) - 1
    return dict(trades=int(signal.sum()), cagr=float(cagr[0]),
                median_rotation=float(np.median(cagr[1:])),
                rotation_percentile=float(np.mean(cagr[0] > cagr[1:])),
                drawdown=float(drawdown), mean_trade_return=float(np.mean(trade_returns)))


def main():
    root = Path(__file__).resolve().parents[1]
    out = root / "research/replication_first/spy_down_day_001"
    config = json.loads((out / "registration_addendum.json").read_text())
    raw = (root / "research/data/spy_down_day_001_sip.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != config["input_sha256"]:
        raise ValueError("Unregistered source")
    bars = pd.DataFrame(json.loads(raw))
    bars.index = pd.to_datetime(bars.t.str[:10])
    expected = xc.get_calendar("XNYS").sessions_in_range("2016-01-01", "2023-12-29")
    if not bars.index.equals(expected) or not np.isfinite(bars[["o", "c"]]).all().all() or (bars[["o", "c"]] <= 0).any().any():
        raise ValueError("Invalid calendar or prices")
    signal = (bars.c / bars.o - 1).shift(1).le(-.01)
    results = {}
    for first, last in [("2016-01-01", "2019-12-31"), ("2020-01-01", "2023-12-29")]:
        group = bars.iloc[1:].loc[first:last]
        years = (pd.Timestamp(last) - pd.Timestamp(first)).days / 365.25
        results[first] = {str(bps): compare(group.o, group.c, signal.loc[group.index].to_numpy(), years, bps / 10000)
                          for bps in (5, 15)}
    later = results["2020-01-01"]["5"]
    results["primary_gate"] = later["cagr"] - later["median_rotation"] >= .01 and later["rotation_percentile"] > .95
    with (out / "results.json").open("x") as stream:
        json.dump(results, stream, indent=2, allow_nan=False)
    print(json.dumps(results))


if __name__ == "__main__":
    main()
