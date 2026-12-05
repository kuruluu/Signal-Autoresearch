"""Registered IEF five-session Treasury auction transfer."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/treasury_auction_audit"


def inputs():
    paths = []
    register = (BASE / "REGISTRATION.txt").read_text(encoding="utf-8-sig")
    for line in register.split("Frozen SHA-256:")[1].strip().splitlines():
        name, digest = line.split()
        path = ROOT / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unregistered input: {name}")
        paths.append(path)
    events = json.loads(paths[0].read_text())
    prices = pd.read_csv(paths[1],index_col="date",parse_dates=True).loc["2016":"2023"]
    distributions = json.loads(paths[2].read_text())
    if len(prices) != 2012 or not prices.index.is_unique or not prices.index.is_monotonic_increasing:
        raise ValueError("Unexpected session coverage")
    if not all(pd.Timestamp(day) in prices.index and row["payable_date"] >= day
               and np.isfinite(row["rate"]) and row["rate"] > 0 for day,row in distributions.items()):
        raise ValueError("Invalid distribution")
    columns = prices[["open","close","adj_open"]]
    if not np.isfinite(columns).all().all() or (columns <= 0).any().any():
        raise ValueError("Invalid prices")
    return events, prices, distributions


def schedule(events, dates):
    eligible = []
    for row in events:
        day = row["auction_date"]
        announcement = row["announcemt_date"]
        if not ("2016-01-01" <= day <= "2023-12-31" and announcement and
                "1980-01-01" <= announcement < day and pd.Timestamp(day) in dates):
            continue
        i = dates.get_loc(pd.Timestamp(day))
        if i >= 5 and i + 6 < len(dates):
            eligible.append(i)
    if len(eligible) != 145 or len(set(eligible)) != 145:
        raise ValueError("Unexpected auction count")
    return np.array(sorted(i+1 for i in eligible if i+1>=10))


def replay(prices, distributions, entries, cost):
    cash, shares, exit_at = 10000., 0, None
    sales, receivables = {}, []
    equity = [cash]
    fills = skipped = 0
    for i,(date,row) in enumerate(prices.iterrows()):
        day = date.date().isoformat()
        event = distributions.get(day)
        if event and shares:
            receivables.append((event["payable_date"], event["rate"]*shares))
        cash += sales.pop(i,0.) + sum(value for pay,value in receivables if pay<day)
        receivables = [(pay,value) for pay,value in receivables if pay>=day]
        sold = exit_at == i
        if sold:
            lag = 3 if day<"2017-09-05" else 2
            sales[i+lag] = shares*row.open*(1-cost)
            shares, exit_at = 0, None
        if i in entries:
            if shares or sales or sold:
                skipped += 1
            else:
                unit = row.open*(1+cost)
                shares = int(cash//unit)
                if shares <= 0:
                    raise ValueError("Account cannot fund a share")
                cash -= shares*unit
                exit_at = i+5
                fills += 1
        equity.append(cash + shares*row.close + sum(sales.values()) + sum(v for _,v in receivables))
    if shares:
        raise ValueError("Position remained open at endpoint")
    return np.asarray(equity), fills, skipped


def evaluate():
    events, prices, distributions = inputs()
    enter = schedule(events, prices.index)
    control = enter-10
    opens = prices.adj_open.to_numpy()
    years = (prices.index[-1]-prices.index[0]).days/365.25
    idx = stationary_indices(len(prices),10000,1/21,np.random.default_rng(463))
    results = {}
    for bps in (5,15):
        stats, curves = {}, []
        for key, entries in (("candidate",enter),("control",control)):
            curve, fills, skips = replay(prices,distributions,set(entries),bps/10000)
            dd = float((1-curve/np.maximum.accumulate(curve)).max())
            stats[key] = {"cagr":float((curve[-1]/curve[0])**(1/years)-1),"drawdown":dd,
                          "drawdown_within":{str(tier):dd<=tier for tier in (.2,.3,.5)},
                          "round_trips":fills,"skipped":skips}
            curves.append(curve)
        paired = np.diff(np.log(curves[0]/curves[1]))
        stats["interval"] = np.quantile(paired[idx].sum(axis=1)/years,[.025,.975]).tolist()
        stats["cagr_gap"] = stats["candidate"]["cagr"] - stats["control"]["cagr"]
        results[str(bps)] = stats
    stress = results["15"]
    return {"events":len(enter),"control_windows_with_auction":sum(
                any(i<=event-1<i+5 for event in enter) for i in control),
            "gross_adjusted_open_mean_post":float(np.mean(opens[enter+5]/opens[enter]-1)),
            "gross_adjusted_open_mean_pre":float(np.mean(opens[control+5]/opens[control]-1)),
            "cost_bps":results,"advance":stress["candidate"]["cagr"]>0 and
            stress["cagr_gap"]>=.005 and stress["interval"][0]>0}
