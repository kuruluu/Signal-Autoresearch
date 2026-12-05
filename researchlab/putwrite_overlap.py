"""Registered bounded PUT index comparison."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/putwrite_audit"


def load(name, digest):
    path = ROOT / "research/data" / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected fingerprint: {name}")
    return path


def drawdown(levels):
    return float((1 - levels / np.maximum.accumulate(levels)).max())


def evaluate():
    put = load("put_cboe_20190418.csv", "db14ebf8ca3a5e806a2c0f364cc583c2b9c61f5d2d83364531892bba23596589")
    spy = load("SPY.csv", "7019af1ceeac8b4305fc321f882de1ec3669253f250793cdc941f93744432640")
    p = pd.read_csv(put, skiprows=7, header=None, names=["date","put"], usecols=[0,1])
    p["date"] = pd.to_datetime(p.date, format="%m/%d/%Y")
    p = p.set_index("date").loc[:"2018-12-31"]
    s = pd.read_csv(spy,index_col="date",parse_dates=True).adj_close.loc[:"2018-12-31"]
    excluded = p.index.difference(s.index).strftime("%Y-%m-%d").tolist()
    if excluded != ["2007-07-04","2007-09-03"] or not p.index.is_unique or not s.index.is_unique:
        raise ValueError("Unexpected calendar mismatch")
    panel = p.join(s.rename("spy"),how="inner")
    if len(panel)!=3020 or not panel.index.equals(s.index) or not np.isfinite(panel).all().all() or (panel<=0).any().any():
        raise ValueError("Unexpected shared range or price levels")
    normal = panel / panel.iloc[0]
    daily = normal.pct_change().iloc[1:]
    logs = np.diff(np.log(normal.to_numpy()),axis=0)
    years = (panel.index[-1]-panel.index[0]).days/365.25
    monthly = normal.groupby(normal.index.to_period("M")).last()
    result={}
    for name in normal:
        dd = drawdown(normal[name].to_numpy())
        result[name] = {"cagr": float(normal[name].iloc[-1]**(1/years)-1),
                        "annualized_volatility":float(daily[name].std()*np.sqrt(252)),
                        "daily_max_drawdown":dd,
                        "monthly_max_drawdown":drawdown(np.r_[1.,monthly[name]]),
                        "drawdown_within":{str(tier): dd<=tier for tier in (.2,.3,.5)}}
    diff = logs[:,0]-logs[:,1]
    idx = stationary_indices(len(diff),10000,1/21,np.random.default_rng(468))
    return {"sessions":len(panel),"excluded":excluded,"stats":result,
            "annual_log_gap":float(diff.sum()/years),
            "paired_interval":np.quantile(diff[idx].sum(axis=1)/years,[.025,.975]).tolist()}
