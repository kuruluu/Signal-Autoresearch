"""Registered SPY preholiday whole-share open-to-close diagnostic."""
import hashlib
import json
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd

from .ariel_holiday import HOLIDAYS
from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/ariel_spy_001"
INPUT = ROOT / "research/data/SPY.csv"


def calendar_pairs():
    cal = xc.get_calendar("XNYS", start="2015-12-01", end="2024-01-10")
    all_days = cal.sessions.tz_localize(None)
    early = set(cal.early_closes.tz_localize(None))
    events = sorted({
        all_days[all_days.searchsorted(day) - 1]
        for day, name in cal.regular_holidays.holidays("2016-01-01", "2024-01-05", return_name=True).items()
        if name in HOLIDAYS and day not in all_days and day.weekday() < 5
    })
    days = all_days[(all_days.year >= 2016) & (all_days.year <= 2023)]
    selected = [day for day in events if day in days]
    controls = set()
    pairs = []
    for day in selected:
        earlier = days[(days < day) & (days >= day - pd.Timedelta(days=28))
                       & (days.weekday == day.weekday())]
        control = next((d for d in earlier[::-1] if d not in controls and d not in events
                        and (d in early) == (day in early)), None)
        if control is not None:
            pairs.append((day, control))
            controls.add(control)
    return days, selected, pairs


def replay(prices, schedule, fee):
    cash = 10000.
    pending = {}
    curve = [cash]
    results = {}
    for i, (day, bar) in enumerate(prices.iterrows()):
        cash += pending.pop(i, 0.)
        previous = curve[-1]
        if day in schedule:
            buy = bar.open * (1 + fee)
            quantity = int(cash // buy)
            if quantity > 0:
                cash -= quantity * buy
                lag = 3 if day < pd.Timestamp("2017-09-05") else 2
                pending[i+lag] = pending.get(i+lag, 0.) + quantity * bar.close * (1 - fee)
            results[day] = (quantity, np.log((cash+sum(pending.values()))/previous))
        curve.append(cash + sum(pending.values()))
    equity = np.array(curve)
    years = (prices.index[-1] - prices.index[0]).days / 365.25
    return {"cagr": float((equity[-1]/equity[0])**(1/years)-1),
            "drawdown": float((1-equity/np.maximum.accumulate(equity)).max()),
            "trades": sum(q > 0 for q, _ in results.values())}, results


def evaluate():
    days, events, pairs = calendar_pairs()
    if hashlib.sha256(INPUT.read_bytes()).hexdigest() != "7019af1ceeac8b4305fc321f882de1ec3669253f250793cdc941f93744432640":
        raise ValueError("Unexpected SPY history")
    price = pd.read_csv(INPUT,index_col="date",parse_dates=True).loc["2016":"2023",["open","close"]]
    if not price.index.equals(days) or not np.isfinite(price).all().all() or (price<=0).any().any():
        raise ValueError("Bad SPY calendar or prices")
    results = {}
    for bps in (5, 15):
        sample, a = replay(price,{x for x,_ in pairs},bps/10000)
        control, b = replay(price,{y for _,y in pairs},bps/10000)
        full, _ = replay(price,set(events),bps/10000)
        gap = pd.Series({x: a[x][1]-b[y][1] for x,y in pairs})
        annual = gap.groupby(gap.index.year).sum().reindex(range(2016,2024),fill_value=0).to_numpy()
        idx = stationary_indices(len(annual),10000,1.,np.random.default_rng(443))
        ci = np.quantile(annual[idx].mean(axis=1),[.025,.975]).tolist()
        results[str(bps)] = {"matched_event":sample,"matched_control":control,"all_events":full,
                             "mean_event_log_gap":float(gap.mean()),"annual_gap_interval":ci,
                             "cagr_gap":sample["cagr"]-control["cagr"]}
    stress=results["15"]
    return {"events":len(events),"pairs":len(pairs),"excluded":len(events)-len(pairs),"by_cost":results,
            "advance":stress["matched_event"]["cagr"]>0 and stress["cagr_gap"]>=.005
                       and stress["annual_gap_interval"][0]>0}
