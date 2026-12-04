"""Versioned P118 ledger with issuer cash release dates."""
import json
import numpy as np
import pandas as pd

from .p118_strategy import BASE, INPUT, OUT, allocations, bootstrap, panel, riskfree, signals, summarize

def simulate(prices,weights,dividends,payables,offset=1,bps=5,commission=1,sell_reserve=1,buyhold=False):
    cash=10000.;shares=0;pending=[];previous=10000.;records=[];trades=[]
    schedule={}
    for quarter,g in prices.groupby(prices.index.to_period('Q')):
        if quarter in weights.index and len(g)>offset:schedule[g.index[offset]]=weights.loc[quarter]
    if buyhold and schedule:schedule={min(schedule):1.}
    for date,bar in prices.iterrows():
        # Entitlement precedes ex-date trading; receivable is NAV, never buying power.
        entitled=shares*float(dividends.get(date,0.))
        if entitled:pending.append((payables[date]+pd.Timedelta(days=1),entitled))
        paid=sum(amount for payable,amount in pending if payable<=date)
        cash+=paid;pending=[p for p in pending if p[0]>date]
        receivable=sum(amount for _,amount in pending)
        if date in schedule:
            weight=float(schedule[date]);assert 0<=weight<=1
            nav=cash+shares*bar.open+receivable
            desired=int(np.floor(weight*nav/bar.open));change=desired-shares
            if change>0:
                fill=bar.open*(1+bps/10000)
                affordable=max(0,int(np.floor((cash-commission)/fill)))
                qty=min(change,affordable)
                if qty:
                    cash-=qty*fill+commission;shares+=qty
                    trades.append({'date':str(date.date()),'side':'buy','quantity':qty,'fill':fill,'fees':commission})
            elif change<0:
                qty=-change;fill=bar.open*(1-bps/10000);fee=commission+sell_reserve
                cash+=qty*fill-fee;shares-=qty
                trades.append({'date':str(date.date()),'side':'sell','quantity':qty,'fill':fill,'fees':fee})
        equity=cash+shares*bar.close+receivable
        if cash<-1e-7 or shares<0 or equity<=0:raise ValueError('Invalid account state')
        records.append({'date':date,'equity':equity,'return':equity/previous-1,'cash':cash,'shares':shares,'receivable':receivable,'dividend_entitlement':entitled,'dividend_paid':paid})
        previous=equity
    return pd.DataFrame(records).set_index('date'),trades



def evaluate():
    actual = json.loads((BASE / "p118_payment_audit/issuer_cash_events.json").read_text())
    payables = {pd.Timestamp(day): pd.Timestamp(row["payable_date"]) for day, row in actual.items()}
    events = json.loads((INPUT / "events.json").read_text())
    if events.get("splits"):
        raise ValueError("Unmodeled split")
    dividends = {
        pd.Timestamp(row["date"], unit="s", tz="UTC").tz_convert("America/New_York")
        .tz_localize(None).normalize(): row["amount"]
        for row in events["dividends"].values()
    }
    full = pd.read_csv(INPUT / "SPY_1993_2023.csv", index_col="date", parse_dates=True)
    prices = full.loc["2003-07-01":]
    if full.index.max() > pd.Timestamp("2023-12-29") or set(payables) != set(dividends).intersection(prices.index):
        raise ValueError("Unexpected event or price coverage")
    historical = pd.read_csv(BASE / "p118_audit/SPY_1993_2019.csv", index_col="date", parse_dates=True)
    training = panel(historical, riskfree(BASE / "p52_audit/F-F_Research_Data_Factors_daily.CSV"))
    weights, control = allocations(training, signals(full))
    stress = dict(offset=2, bps=10, commission=5)
    later = prices.loc["2020-01-01":]
    cases = {
        "strategy": (prices, weights, {}),
        "control": (prices, control, {}),
        "fixed50": (prices, pd.Series(.5, index=weights.index), {}),
        "buyhold": (prices, pd.Series(1., index=weights.index), {"buyhold": True}),
        "stress": (prices, weights, stress),
        "stress_control": (prices, control, stress),
        "later_reset_strategy": (later, weights, {}),
        "later_reset_control": (later, control, {}),
    }
    runs = {name: simulate(price, w, dividends, payables, **params)
            for name, (price, w, params) in cases.items()}
    summary = {name: summarize(*run) for name, run in runs.items()}
    intervals = [bootstrap(runs["strategy"][0], runs["control"][0], block) for block in (4, 8, 12)]
    prior = json.loads((OUT / "results.json").read_text())
    pairs = (("strategy", "control"), ("stress", "stress_control"),
             ("later_reset_strategy", "later_reset_control"))
    change = {
        a: {label: metrics[a]["net_cagr"] - metrics[b]["net_cagr"]
            for label, metrics in (("modeled_dates", prior["summary"]), ("issuer_dates", summary))}
        for a, b in pairs
    }
    passes = (summary["strategy"]["net_cagr"] > 0
              and change["strategy"]["issuer_dates"] >= .01
              and all(row["cagr_advantage_ci95"][0] > 0 for row in intervals)
              and all(change[name]["issuer_dates"] > 0 for name in ("stress", "later_reset_strategy")))
    tiers = {
        str(limit): summary["strategy"]["daily_close_max_drawdown"] <= limit
        and all(row["strategy_drawdown_95_percentile"] <= limit for row in intervals)
        for limit in (.5, .3, .2)
    }
    return {"summary": summary, "bootstrap": intervals, "cagr_advantage": change,
            "primary_gate_pass": passes, "provisional_drawdown_compliance": tiers,
            "independent_confirmation": False}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
