"""Score the registered U.S. gold shock mechanism and funded sleeve replay."""
import hashlib
import json
from math import floor

import numpy as np

from researchlab.gld_shock_capture import BASE, OUT
from researchlab.research_review import read_records, require_review_complete


def events_by_period(dates, shock_returns):
    groups = {}
    for label, start, end in (("2018-2020", "2018-01-01", "2020-12-31"),
                              ("2021-2023", "2021-01-01", "2023-12-31")):
        positions = [i for i in range(505, len(dates)-16)
                     if start <= dates[i] and dates[i+16] <= end]
        selected = []
        for i in positions:
            if selected and i < selected[-1]+16:
                continue
            if shock_returns[i] < np.quantile(shock_returns[i-504:i], .025):
                selected.append(i)
        groups[label] = (positions, selected)
    return groups


def bootstrap_premium(groups, gold):
    rng = np.random.default_rng(621)
    pieces, weights = [], []
    for positions, events in groups.values():
        if not events:
            raise ValueError("No shock events in a registered subperiod")
        n = len(positions)
        event_set = set(events)
        labels = np.array([p in event_set for p in positions])
        returns = gold[np.array(positions)+16]/gold[np.array(positions)+1]-1
        starts = rng.integers(n, size=(10000, (n+29)//30))
        ix = ((starts[:, :, None]+np.arange(30))%n).reshape(10000, -1)[:, :n]
        draws, flags = returns[ix], labels[ix]
        counts = flags.sum(axis=1)
        conditional = np.divide((draws*flags).sum(axis=1), counts,
                                out=np.full(len(counts), np.nan), where=counts>0)
        pieces.append(conditional-draws.mean(axis=1))
        weights.append(len(events))
    pooled = np.average(pieces, axis=0, weights=weights)
    finite = pooled[np.isfinite(pooled)]
    if len(finite)<9500:
        raise ValueError("Too many bootstrap replicates missing event support")
    return np.quantile(finite,[.025,.975]).tolist(), len(finite)


def replay(dates, market, dividends, events, fee, mode):
    start = next(i for i,d in enumerate(dates) if d >= "2018-01-01")
    end = len(dates)-1
    core_budget = 10000 if mode=="spy" else 8000
    core_shares = floor(core_budget/(market["SPY"][dates[start]][0]*(1+fee)))
    core_cash = core_budget-core_shares*market["SPY"][dates[start]][0]*(1+fee)
    sleeve_cash = 10000-core_budget
    gold = 0
    pending = {}
    cash_available_at = start
    exit_at = None
    entries = {i+1 for i in events}
    values = [10000.]
    trades = skipped = 0
    for i in range(start,end+1):
        day = dates[i]
        so, sc = market["SPY"][day]
        go, gc = market["GLD"][day]
        for pay in [p for p in pending if p<=day]:
            core_cash += pending.pop(pay)
        if i>start and day in dividends:
            rate,pay = dividends[day]
            pending[pay] = pending.get(pay,0)+rate*core_shares
        if gold and (i==exit_at or i==end):
            sleeve_cash += gold*go*(1-fee)
            gold = 0
            cash_available_at = i+2
        entry = (mode=="static_gold" and i==start) or (mode=="timed_gold" and i in entries)
        if entry:
            if gold or i<cash_available_at:
                skipped += 1
            else:
                gold = floor(sleeve_cash/(go*(1+fee)))
                sleeve_cash -= gold*go*(1+fee)
                trades += int(gold>0)
                exit_at = i+15 if mode=="timed_gold" else end
        if i==end:
            core_cash += core_shares*so*(1-fee)
            core_shares = 0
        values.append(core_cash+sleeve_cash+sum(pending.values())+core_shares*sc+gold*gc)
    values = np.array(values)
    dd = float(1-np.min(values/np.maximum.accumulate(values)))
    years = (np.datetime64(dates[end])-np.datetime64(dates[start])).astype(int)/365.2425
    return dict(net_cagr=float((values[-1]/10000)**(1/years)-1), ending_equity=float(values[-1]),
                max_drawdown=dd, gold_entries=trades, settlement_skips=skipped,
                tiers=[p for p in (20,30,50) if dd<=p/100])


def evaluate(inputs):
    days, market, div = inputs["sessions"], inputs["market"], inputs["dividends"]
    so, sc = np.array([market["SPY"][d] for d in days]).T
    go, gc = np.array([market["GLD"][d] for d in days]).T
    distribution = np.array([div[d][0] if d in div else 0 for d in days])
    sr = np.r_[np.nan,(sc[1:]+distribution[1:])/sc[:-1]-1]
    spy_total_open = np.cumprod(np.r_[1.,(so[1:]+distribution[1:])/so[:-1]])
    groups = events_by_period(days,sr)
    summary = {}
    for label,(positions,events) in groups.items():
        e,p = np.array(events,dtype=int),np.array(positions,dtype=int)
        if not len(e):
            raise ValueError("No events to evaluate")
        gold_horizons = {str(h):float(np.mean(go[e+h+1]/go[e+1]-1)) for h in (1,5,15)}
        stock_horizons = {str(h):float(np.mean(spy_total_open[e+h+1]/spy_total_open[e+1]-1))
                          for h in (1,5,15)}
        control = float(np.mean(go[p+16]/go[p+1]-1))
        summary[label] = dict(events=[days[i] for i in e], controls=len(p),
                              gl_shock_day=float(np.mean(gc[e]/gc[e-1]-1)),
                              spy_shock_day=float(np.mean(sr[e])),
                              gld_delayed=gold_horizons, spy_delayed=stock_horizons,
                              gld_control_15=control, event_premium_15=gold_horizons["15"]-control)
    all_events = [i for _,events in groups.values() for i in events]
    pooled = float(np.average([r["event_premium_15"] for r in summary.values()],
                              weights=[len(r["events"]) for r in summary.values()]))
    interval, bootstrap_draws = bootstrap_premium(groups,go)
    portfolio = {label:{mode:replay(days,market,div,all_events,cost,mode)
                        for mode in ("timed_gold","static_gold","cash","spy")}
                 for label,cost in (("base",.0005),("stress",.0015))}
    stress = portfolio["stress"]
    timed = stress["timed_gold"]
    enough = len(all_events)>=10 and min(len(r["events"]) for r in summary.values())>=4
    advance = (enough and interval[0]>0 and all(r["event_premium_15"]>0 for r in summary.values())
               and timed["net_cagr"]>max(stress["static_gold"]["net_cagr"],stress["cash"]["net_cagr"])
               and timed["max_drawdown"]<=stress["cash"]["max_drawdown"])
    return dict(subperiods=summary, pooled_premium=pooled, pooled_ci95=interval,
                bootstrap_draws=bootstrap_draws, enough_events=enough, portfolio=portfolio, advance=advance)


if __name__ == "__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"gld_shock_raw_inputs.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != json.loads((OUT/"INPUT_QUALITY.json").read_text())["input_sha256"]:
        raise ValueError("Inputs diverge from frozen digest")
    result = dict(input_sha256=digest, **evaluate(json.loads(raw)))
    output = json.dumps(result,indent=2,allow_nan=False)+"\n"
    (OUT/"RESULTS.json").write_text(output,encoding="utf-8")
    print(output)
