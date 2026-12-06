"""Score the registered delayed BDI timing transfer."""
from bisect import bisect_left
from datetime import date
from hashlib import sha256
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from researchlab.baltic_dry_equity_capture import BASE, OUT
from researchlab.research_review import read_records, require_review_complete


def holdings(data):
    days = data["sessions"]
    months = pd.period_range("2016-01","2023-12",freq="M")
    entries = [days[bisect_left(days,f"{month}-08")] for month in months]
    rates = sorted(data["rates"])
    records = []
    for month,entry,exit_day in zip(months[:-1],entries[:-1],entries[1:],strict=True):
        cutoff = bisect_left(rates,entry)-1
        if cutoff < 0:
            raise ValueError("Missing prior cash rate")
        rate_day = rates[cutoff]
        delta = (date.fromisoformat(exit_day)-date.fromisoformat(entry)).days
        cash = (1+data["rates"][rate_day]/100)**(delta/365)
        dividends = sum(v for d,v in data["dividends"].items() if entry<d<=exit_day)
        gross = (data["opens"][exit_day]+dividends)/data["opens"][entry]
        x = np.log(data["bdi"][str(month)]/data["bdi"][str(month-3)])
        if "2018-03" <= str(month) <= "2018-05":
            x = np.nan
        records.append(dict(entry=entry,exit=exit_day,cash=cash,gross=gross,x=x,y=np.log(gross/cash)))
    return pd.DataFrame(records,index=months[:-1])


def regression(frame):
    rows = frame.dropna(subset=["x","y"])
    fit = sm.OLS(rows.y,sm.add_constant(rows.x)).fit(cov_type="HAC",cov_kwds={"maxlags":3})
    return dict(n=len(rows),slope=float(fit.params["x"]),ci95=fit.conf_int().loc["x"].tolist(),
                adjusted_r2_pct=float(100*fit.rsquared_adj))


def forecasts(frame):
    target = frame.loc["2020-01":].copy()
    rows = frame.dropna(subset=["x","y"])
    for month,row in target.dropna(subset=["x"]).iterrows():
        history = rows.loc[rows.exit < row.entry]
        if len(history) < 30:
            continue
        beta,alpha = np.polyfit(history.x,history.y,1)
        target.loc[month,"prediction"] = alpha+beta*row.x
        target.loc[month,"benchmark"] = history.y.mean()
        target.loc[month,"last_training_exit"] = history.exit.max()
    return target


def bootstrap(values):
    y = np.asarray(values,dtype=float)
    n = len(y)
    rng = np.random.default_rng(699)
    starts = rng.integers(n,size=(20000,(n+5)//6))
    indices = ((starts[...,None]+np.arange(6)) % n).reshape(20000,-1)[:,:n]
    samples = y[indices]
    counts = np.isfinite(samples).sum(axis=1)
    means = np.nansum(samples[counts>0],axis=1)/counts[counts>0]
    return dict(mean=float(np.nanmean(y)),ci95=np.quantile(means,[.025,.975]).tolist())


def score(frame):
    mean_loss = (frame.y-frame.benchmark)**2
    model_loss = (frame.y-frame.prediction)**2
    output = dict(n=int(frame.prediction.count()),model_mse=float(model_loss.mean()),
                  mean_mse=float(mean_loss.mean()),loss_improvement=bootstrap(mean_loss-model_loss),
                  long_months=int((frame.prediction>0).sum()))
    for bp in (10,25):
        cost = bp/10000
        long = frame.gross*(1-cost)/(1+cost)
        timing = long.where(frame.prediction>0,frame.cash).where(frame.prediction.notna())
        output[str(bp)] = dict(vs_cash_bp=bootstrap((timing-frame.cash)*10000),
                               vs_always_long_bp=bootstrap((timing-long)*10000))
    return output


def main():
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"bdi_raw_inputs.json").read_bytes()
    quality = json.loads((OUT/"INPUT_QUALITY.json").read_text())
    if sha256(raw).hexdigest() != quality["input_sha256"]:
        raise ValueError("Input digest mismatch")
    all_rows = holdings(json.loads(raw))
    current = forecasts(all_rows)
    aligned = current.dropna(subset=["prediction"])
    if not (aligned.last_training_exit < aligned.entry).all():
        raise ValueError("Non-mature label used")
    pooled,early,late = (score(x) for x in (
        current,current.loc[:"2021-12"],current.loc["2022-01":]))
    current_fit = regression(aligned)
    result = dict(input_sha256=quality["input_sha256"],
                  proxy_2016_2019=regression(all_rows.loc[:"2019-12"]),
                  pooled=pooled,early=early,late=late,pooled_descriptive=current_fit,
                  strict_maturity_verified=True, advance=(
                      pooled["n"]>=40 and min(early["n"],late["n"])>=18
                      and current_fit["slope"]>0 and pooled["loss_improvement"]["ci95"][0]>0
                      and min(s["loss_improvement"]["mean"] for s in (early,late))>0
                      and all(pooled["25"][k]["ci95"][0]>0 for k in ("vs_cash_bp","vs_always_long_bp"))))
    (OUT/"RESULTS.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
