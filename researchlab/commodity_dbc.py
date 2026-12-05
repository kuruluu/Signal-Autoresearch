"""Registered DBC quarterly timing and cash-account replay."""
import json
from concurrent.futures import ThreadPoolExecutor
from math import floor

import numpy as np
import pandas as pd

from researchlab.commodity_dbc_capture import BASE
from researchlab.commodity_fx import FX, load


def forecasts(data, fx):
    dates = [*data["boundaries"].values(), max(data["quotes"])]
    quotes = data["quotes"]
    mid = lambda date: (quotes[date]["bp"] + quotes[date]["ap"]) / 2
    returns = np.array([
        (mid(end) + sum(a["rate"] for a in data["dividends"]
                        if start < a["ex_date"] <= end)) / mid(start) - 1
        for start, end in zip(dates, dates[1:])
    ])
    starts = pd.PeriodIndex(list(data["boundaries"]), freq="Q")
    anchors = []
    for quarter in starts.insert(0, starts[0] - 1):
        cutoff = quarter.start_time - pd.Timedelta(days=7)
        available = fx.loc[:cutoff]
        if cutoff - available.index[-1] > pd.Timedelta(days=7):
            raise ValueError(f"Stale FX anchor at {quarter}")
        anchors.append(available.iloc[-1].to_numpy())
    basket = np.diff(np.log(anchors), axis=0) @ np.array([1, -1, 1, -1]) / 4
    designs = np.column_stack((np.ones(len(returns)), np.r_[np.nan, np.nan, returns[:-2]], basket))
    start_index = starts.get_loc("2020Q2")
    rows = []
    for i in range(start_index, len(returns)):
        if i - 3 < 12:
            raise ValueError("Insufficient training quarters")
        fits = [
            designs[i, :width] @ np.linalg.lstsq(
                designs[2:i-1, :width], returns[2:i-1], rcond=None
            )[0]
            for width in (2, 3)
        ]
        rows.append(fits)
    return dates[start_index:], np.array(rows), returns[start_index:]


def replay(data, dates, weights, bps):
    cash, shares = 10000.0, 0
    receivable = {}
    marks, exposure, checkpoints = [cash], [], []
    trades, unfilled = 0, 0
    targets = dict(zip(dates, [*weights, 0.0]))
    ex_dates = {a["ex_date"]: a for a in data["dividends"]}
    for date, close in sorted(data["closes"].items()):
        if not dates[0] <= date <= dates[-1]:
            continue
        if date in ex_dates:
            a = ex_dates[date]
            pay = a["payable_date"]
            receivable[pay] = receivable.get(pay, 0) + shares * a["rate"]
        for pay in sorted(receivable):
            if pay <= date:
                cash += receivable.pop(pay)
        owed = sum(receivable.values())
        if date in targets:
            quote = data["quotes"][date]
            bid = quote["bp"] * (1 - bps / 10000)
            ask = quote["ap"] * (1 + bps / 10000)
            mid = (quote["bp"] + quote["ap"]) / 2
            checkpoints.append(cash + owed + shares * mid)
            weight = targets[date]
            if weight == 1 and shares:
                order = 0
            else:
                target = floor(weight * (cash + shares * mid) / mid)
                order = target - shares
            if order > 0:
                requested = min(order, floor(cash / ask))
                quantity = min(requested, int(quote["as"]) * 100)
                cash -= quantity * ask
                shares += quantity
            else:
                requested = -order
                quantity = min(requested, int(quote["bs"]) * 100)
                cash += quantity * bid
                shares -= quantity
            trades += bool(quantity)
            unfilled += requested - quantity
        price = quote["bp"] * 0.999 if date == dates[-1] else close
        equity = cash + shares * price + owed
        marks.append(equity)
        exposure.append(shares * price / equity)
    checkpoints[-1] = marks[-1]
    curve = np.array(marks)
    days = (pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days
    metrics = dict(cagr=float((curve[-1] / curve[0]) ** (365.25 / days) - 1),
                   max_drawdown=float(np.max(1 - curve / np.maximum.accumulate(curve))),
                   average_weight=float(np.mean(exposure)), trades=trades,
                   unfilled_shares=unfilled, terminal_shares=shares)
    return metrics, np.diff(np.log(checkpoints))


def score(data, fx):
    dates, predictions, outcomes = forecasts(data, fx)
    count = len(outcomes)
    starts = np.random.default_rng(486).integers(count, size=(5000, (count + 3) // 4))
    samples = ((starts[..., None] + np.arange(4)) % count).reshape(5000, -1)[:, :count]
    result = dict(quarters=count, mse=np.mean((predictions - outcomes[:, None]) ** 2, axis=0).tolist())
    for label, bps in (("base", 2), ("stress", 10)):
        baseline, base_returns = replay(data, dates, predictions[:, 0] > 0, bps)
        candidate, fx_returns = replay(data, dates, predictions[:, 1] > 0, bps)
        static, _ = replay(data, dates, np.full(count, 0.5), bps)
        interval = np.quantile((fx_returns - base_returns)[samples].mean(axis=1), [0.025, 0.975])
        result[label] = dict(baseline=baseline, candidate=candidate, static=static,
                             excess_mean_log_return_interval=interval.tolist())
    stress = result["stress"]
    candidate = stress["candidate"]
    result["advance"] = (
        candidate["cagr"] > max(0, stress["baseline"]["cagr"], stress["static"]["cagr"])
        and stress["excess_mean_log_return_interval"][0] > 0
        and candidate["max_drawdown"] <= 0.5
    )
    return result


if __name__ == "__main__":
    directory = BASE / "commodity_fx_audit"
    data = json.loads((directory / "dbc_raw_input.json").read_text())
    with ThreadPoolExecutor(max_workers=4) as pool:
        fx = pd.concat(list(pool.map(load, FX)), axis=1).dropna()
    result = json.dumps(score(data, fx), indent=2) + "\n"
    (directory / "execution").mkdir(exist_ok=True)
    (directory / "execution" / "RESULTS.json").write_text(result, encoding="utf-8")
    print(result)

