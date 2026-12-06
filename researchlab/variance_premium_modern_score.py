"""Score the registered expanding modern variance-premium forecasts."""
import hashlib
import json

import numpy as np

from researchlab.variance_premium_modern_capture import BASE, OUT
from researchlab.research_review import read_records, require_review_complete


def targets(data,horizon):
    wealth = data["open_wealth"]
    market = {}
    for day in data["sessions"]:
        market.setdefault(day[:7],day)
    months = sorted(market)
    output = {}
    for i, month in enumerate(months):
        if i+horizon+1 >= len(months) or month not in data["predictors"]:
            continue
        entry, exit_day = market[months[i+1]], market[months[i+1+horizon]]
        rate_month = months[i-1]
        rate = data["rates"][rate_month+"-01"]
        signal = data["predictors"][month]
        output[month] = dict(signal=signal["date"],entry=entry,exit=exit_day,
                             premium=signal["premium"],iv=signal["iv"],
                             target=100/horizon*np.log(wealth[exit_day]/wealth[entry])-rate/12)
    return output


def forecasts(data,horizon):
    rows = targets(data,horizon)
    collection = {}
    timing = {}
    for month,current in rows.items():
        training = [r for old,r in rows.items() if old<month and r["exit"]<current["entry"]]
        if len(training)<36:
            continue
        if max(r["exit"] for r in training)>current["signal"]:
            raise ValueError("Unmatured forecast target in training")
        y = np.array([r["target"] for r in training])
        fits = {k:np.polyfit([r[k] for r in training],y,1) for k in ("premium","iv")}
        errors = {k:float((current["target"]-np.polyval(v,current[k]))**2) for k,v in fits.items()}
        errors["mean"] = float((current["target"]-y.mean())**2)
        collection[month] = errors
        timing[month] = dict(training=len(training),latest_exit=max(r["exit"] for r in training),
                             signal=current["signal"],entry=current["entry"],exit=current["exit"],
                             slope=float(fits["premium"][0]))
    return collection,timing


def errors_summary(rows):
    mse = {k:float(np.mean([r[k] for r in rows])) for k in ("premium","iv","mean")}
    return dict(n=len(rows),mse=mse,
                r2_vs={k:1-mse["premium"]/mse[k] for k in ("iv","mean")})


def confidence(errors,calendar):
    series = np.array([[errors[d][k]-errors[d]["premium"] if d in errors else np.nan
                        for k in ("iv","mean")] for d in calendar])
    n = len(series)
    rng = np.random.default_rng(630)
    starts = rng.integers(n,size=(10000,(n+5)//6))
    index = ((starts[:,:,None]+np.arange(6))%n).reshape(10000,-1)[:,:n]
    draws = np.nanmean(series[index],axis=1)
    limits = np.quantile(draws,[.025,.975],axis=0)
    return {k:limits[:,i].tolist() for i,k in enumerate(("iv","mean"))}


def evaluate(data):
    result = {}
    for horizon in (3,1):
        errors,timing = forecasts(data,horizon)
        first,last = min(errors),max(errors)
        calendar = [d for d in sorted(data["month_ends"]) if first<=d<=last]
        pooled = errors_summary(list(errors.values()))
        subperiods = {name:errors_summary([r for d,r in errors.items() if start<=d<=end])
                      for name,start,end in (("2019-2020","2019-01","2020-12"),
                                             ("2021-2023","2021-01","2023-12"))}
        positive = sum(v["slope"]>0 for v in timing.values())
        ci = confidence(errors,calendar)
        result[str(horizon)] = dict(pooled=pooled,subperiods=subperiods,
                                    improvements_ci95=ci,positive_slopes=positive,
                                    timing_audit=timing)
    q = result["3"]
    gate = (q["pooled"]["n"]>=45 and q["positive_slopes"]>q["pooled"]["n"]/2
            and all(v[0]>0 for v in q["improvements_ci95"].values())
            and all(r["n"]>=12 and min(r["r2_vs"].values())>0 for r in q["subperiods"].values()))
    return dict(horizons=result,advance=gate)


if __name__=="__main__":
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"vrp_raw_modern_inputs.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != json.loads((OUT/"MODERN_INPUT_QUALITY.json").read_text())["input_sha256"]:
        raise ValueError("Inputs diverge from frozen capture")
    results = dict(input_sha256=digest,**evaluate(json.loads(raw)))
    (OUT/"MODERN_RESULTS.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({k:{x:v for x,v in group.items() if x!="timing_audit"}
                      for k,group in results["horizons"].items()},indent=2))
    print("Advance",results["advance"])
