"""BLS payroll-date SPY return decomposition and matched account replay."""
import hashlib
import json
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd

from .ariel_spy import replay
from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research/replication_first/macro_release_audit"


def evaluate():
    labels = (BASE / "RELEASE_DATES.txt").read_bytes().replace(b"\r\n", b"\n")
    path = ROOT / "research/data/SPY.csv"
    if hashlib.sha256(labels).hexdigest() != "a14bdde368519a6d7b4a35a5b6540e656b3a346f782976265a0bcade89e16b60":
        raise ValueError("Unexpected BLS release digest")
    if hashlib.sha256(path.read_bytes()).hexdigest() != "7019af1ceeac8b4305fc321f882de1ec3669253f250793cdc941f93744432640":
        raise ValueError("Unexpected SPY price digest")
    dates = pd.DatetimeIndex(pd.to_datetime(labels.decode().splitlines()))
    full = pd.read_csv(path,index_col="date",parse_dates=True)
    prices = full.loc["2016":"2023"]
    cal = xc.get_calendar("XNYS",start="2015-12-01",end="2024-01-10")
    schedule = cal.sessions_in_range("2016-01-04","2023-12-29").tz_localize(None)
    early = set(cal.early_closes.tz_localize(None))
    if not prices.index.equals(schedule) or not dates.is_unique or len(dates)!=96:
        raise ValueError("Unexpected market or event coverage")
    events = dates.intersection(schedule).sort_values()
    if len(events)!=94:
        raise ValueError("Unexpected market-closed releases")
    used = set()
    pairs, excludes = [], []
    for event in events:
        possible = schedule[(schedule < event) & (schedule >= event-pd.Timedelta(days=28))
                            & (schedule.weekday==event.weekday())]
        control = next((d for d in possible[::-1] if d not in used and d not in dates
                        and (d in early)==(event in early)),None)
        if control is None:
            excludes.append(event.date().isoformat())
        else:
            pairs.append((event,control))
            used.add(control)
    accounts = list(zip(*pairs))
    overnight = np.log(full.adj_open/full.adj_close.shift())
    intraday = np.log(full.adj_close/full.adj_open)
    decomposition = {}
    for name, series in (("overnight",overnight),("intraday",intraday),("close_to_close",overnight+intraday)):
        a,b=[series.loc[list(keys)].to_numpy() for keys in accounts]
        if not np.isfinite([a,b]).all():
            raise ValueError("Nonfinite event returns")
        decomposition[name] = float(np.mean(a-b))
    idx = stationary_indices(len(prices),10000,1/21,np.random.default_rng(475))
    years = (prices.index[-1]-prices.index[0]).days/365.25
    result = {}
    for bps in (5,15):
        runs = [replay(prices,set(days),bps/10000) for days in accounts]
        a,b=[r[0] for r in runs]
        # Trade P&L is recognized on the session close. Settlement changes cash, not equity.
        daily = np.zeros((2,len(prices)))
        for k,(_,marks) in enumerate(runs):
            for day,(_,log_return) in marks.items():
                daily[k,prices.index.get_loc(day)] = log_return
        for k,metrics in enumerate((a,b)):
            if not np.isclose(np.expm1(daily[k].sum()/years),metrics["cagr"]):
                raise ValueError("Daily and terminal returns disagree")
        paired=daily[0]-daily[1]
        result[str(bps)]={"candidate":a,"control":b,"cagr_gap":a["cagr"]-b["cagr"],
                          "paired_interval":np.quantile(paired[idx].sum(axis=1)/years,[.025,.975]).tolist()}
    stress=result["15"]
    return {"matched":len(pairs),"unmatched":excludes,"mean_paired_log_return":decomposition,
            "cost_bps":result,"advance":stress["candidate"]["cagr"]>0 and stress["cagr_gap"]>=.005
            and stress["paired_interval"][0]>0}

