"""Registered George–Hwang sector transfer on bounded historical inputs."""
import hashlib
import json
from datetime import date
from pathlib import Path

import exchange_calendars as xc
import numpy as np

from .reality_check import stationary_indices

SYMBOLS = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
CAPITAL = 10_000


def load(path, digest):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected input digest: {path.name}")
    return json.loads(raw)


def inputs(root):
    bars = load(root / "p06_sector_feasibility_bars.json",
                "783d8b862ccf92aa24df856d881caba1c445e7dd55e006e77d5b2dcb7d9ce9ed")
    distributions = load(root / "p06_sector_issuer_distributions.json",
                         "437140e7764a5cd2f9e92e63834f9c120e722cc6bfc5a8a47f896535c8157c1d")
    sessions = xc.get_calendar("XNYS").sessions_in_range("2016-01-01", "2023-12-29")
    dates = [str(session.date()) for session in sessions]
    date_set = set(dates)
    opens, closes = [], []
    events = {}
    for asset, ticker in enumerate(SYMBOLS):
        rows = bars[ticker]
        if [row["t"][:10] for row in rows] != dates:
            raise ValueError(f"Unexpected calendar for {ticker}")
        opens.append([row["o"] for row in rows])
        closes.append([row["c"] for row in rows])
        seen = set()
        for row in distributions[ticker]:
            ex, pay, rate = row["ex_date"], row["payable_date"], row["rate"]
            if ex not in date_set or ex in seen or date.fromisoformat(pay) < date.fromisoformat(ex):
                raise ValueError(f"Invalid distribution dates for {ticker}: {row}")
            if not np.isfinite(rate) or rate <= 0:
                raise ValueError(f"Invalid distribution amount for {ticker}: {row}")
            seen.add(ex)
            events.setdefault(ex, []).append((asset, pay, rate))
    opens, closes = np.array(opens).T, np.array(closes).T
    if not all(np.isfinite(panel).all() and (panel > 0).all() for panel in (opens, closes)):
        raise ValueError("Invalid prices")
    warmup = dates.index("2017-01-03")
    return dates[warmup:], opens[warmup:], closes[warmup:], events


def formations(dates, closes):
    plans = {}
    for i in range(251, len(dates) - 1):
        if dates[i][:7] != dates[i + 1][:7]:
            proximity = closes[i] / closes[i - 251:i + 1].max(axis=0)
            plans[i + 1] = np.argsort(-proximity, kind="stable")[:3]
    if not plans or dates[min(plans)] != "2018-02-01":
        raise ValueError("Unexpected first execution date")
    return plans


def replay(dates, opens, closes, events, plans, cost, select):
    start = min(plans)
    shares = np.zeros(len(SYMBOLS), dtype=int)
    target = shares.copy()
    cash = float(CAPITAL)
    sales, dividends = {}, []
    equity, cash_weights = [cash], []
    turnover = fees = 0.
    for i in range(start, len(dates)):
        day = dates[i]
        prior_equity = equity[-1]
        for asset, pay, rate in events.get(day, ()):
            dividends.append((pay, shares[asset] * rate))
        cash += sum(value for pay, value in dividends if pay < day)
        dividends = [(pay, value) for pay, value in dividends if pay >= day]
        cash += sales.pop(i, 0.)
        if i in plans:
            chosen = plans[i] if select else np.arange(len(SYMBOLS))
            target = np.zeros_like(shares)
            target[chosen] = np.floor(prior_equity / len(chosen) / closes[i - 1, chosen]).astype(int)
        sold = np.maximum(shares - target, 0)
        gross = float(sold @ opens[i])
        shares -= sold
        if gross:
            sales[i + 2] = gross * (1 - cost)
        turnover += gross
        fees += gross * cost
        for asset, price in enumerate(opens[i]):
            unit_cost = price * (1 + cost)
            quantity = min(target[asset] - shares[asset], int(cash // unit_cost))
            cash -= quantity * unit_cost
            shares[asset] += quantity
            turnover += quantity * price
            fees += quantity * price * cost
        if cash < 0 or (shares < 0).any():
            raise ValueError("Negative settled cash or shares")
        equity.append(float(cash + shares @ closes[i] + sum(sales.values())
                            + sum(value for _, value in dividends)))
        cash_weights.append(cash / equity[-1])
    curve = np.asarray(equity)
    stats = {
        "max_drawdown": float((1 - curve / np.maximum.accumulate(curve)).max()),
        "turnover_dollars": turnover,
        "fees_dollars": fees,
        "mean_settled_cash_weight": float(np.mean(cash_weights)),
        "ending_equity": float(curve[-1]),
    }
    return stats, curve


def evaluate(dates, opens, closes, events):
    plans = formations(dates, closes)
    trade_dates = dates[min(plans):]
    early = sum(day < "2020-01-01" for day in trade_dates)
    years = (date.fromisoformat(trade_dates[-1]) - date.fromisoformat(dates[min(plans) - 1])).days / 365.25
    early_years = (date.fromisoformat(trade_dates[early - 1]) -
                   date.fromisoformat(dates[min(plans) - 1])).days / 365.25
    indices = stationary_indices(len(trade_dates), 5000, 1 / 21, np.random.default_rng(606))
    results = {}
    for bps in (5, 15):
        strategy, signal = replay(dates, opens, closes, events, plans, bps / 10000, True)
        benchmark, control = replay(dates, opens, closes, events, plans, bps / 10000, False)
        for stats, curve in ((strategy, signal), (benchmark, control)):
            stats["cagr"] = float((curve[-1] / curve[0]) ** (1 / years) - 1)
            stats["slice_cagr"] = [
                float((curve[early] / curve[0]) ** (1 / early_years) - 1),
                float((curve[-1] / curve[early]) ** (1 / (years - early_years)) - 1),
            ]
        paired = np.diff(np.log(np.stack((signal, control), axis=1)), axis=0)
        annualized = np.expm1(paired[indices].sum(axis=1) / years)
        interval = np.quantile(annualized[:, 0] - annualized[:, 1], [.025, .975])
        excess = strategy["cagr"] - benchmark["cagr"]
        slices = [a - b for a, b in zip(strategy["slice_cagr"], benchmark["slice_cagr"])]
        results[str(bps)] = {
            "strategy": strategy, "benchmark": benchmark, "excess_cagr": excess,
            "slice_excess_cagr": slices, "bootstrap_interval": interval.tolist(),
        }
    stress = results["15"]
    return {
        "first_trade": trade_dates[0], "last_mark": trade_dates[-1],
        "sessions": len(trade_dates), "formations": len(plans), "cost_bps": results,
        "advance": bool(stress["excess_cagr"] >= .01
                        and min(stress["slice_excess_cagr"]) > 0
                        and stress["bootstrap_interval"][0] > 0),
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(*inputs(Path("research/data"))), indent=2))
