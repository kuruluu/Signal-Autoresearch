"""Score the registered historical and fixed-forecast BTC hour-pair."""
from hashlib import sha256
import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

from researchlab.btc_hourly_predictability_capture import BASE,HISTORICAL,HOURS,MODERN,OUT,utc
from researchlab.research_review import read_records, require_review_complete


def pairs(candles, span):
    calendar = pd.date_range(*span, freq="D")
    rows = []
    for day in calendar:
        start = utc(day.date().isoformat())
        bars = [candles.get(str(start+hour*3600)) for hour in HOURS]
        if all(row is not None and row[2] > 0 for row in bars):
            a,b,c,d = (row[1] for row in bars)
            rows.append((np.log(b/a),np.log(d/c)))
        else:
            rows.append((np.nan,np.nan))
    return pd.DataFrame(rows,columns=["x","y"],index=calendar)


def bootstrap(values):
    values = np.asarray(values,dtype=float)
    n = len(values)
    rng = np.random.default_rng(693)
    starts = rng.integers(n,size=(20000,(n+13)//14))
    indices = ((starts[...,None]+np.arange(14)) % n).reshape(20000,-1)[:,:n]
    paths = values[indices]
    count = np.isfinite(paths).sum(axis=1)
    if not count.any():
        return dict(n=0,nominal=n,mean=None,ci95=None)
    means = np.nansum(paths[count>0],axis=1)/count[count>0]
    return dict(n=int(np.isfinite(values).sum()),nominal=n,mean=float(np.nanmean(values)),
                ci95=np.quantile(means,[.025,.975]).tolist())


def gross_proxy(frame, marks):
    returns = []
    for day in frame.index:
        candles = marks[str(utc(day.date().isoformat()))]
        a,b = candles["entry"],candles["exit"]
        returns.append(b[0]/a[0] if a and b and min(a[2],b[2])>0 else np.nan)
    return pd.Series(returns,index=frame.index).where(frame.y.notna())


def compare(frame):
    delta_mean = (frame.y-frame.historical_mean)**2-(frame.y-frame.prediction)**2
    delta_zero = frame.y**2-(frame.y-frame.prediction)**2
    gains = {"forecast_vs_mean":bootstrap(delta_mean),"forecast_vs_zero":bootstrap(delta_zero)}
    active = frame.prediction > 0
    traded = frame.gross.where(active).dropna()
    mean_gross = traded.mean()
    gains["trade_days"] = len(traded)
    gains["breakeven_cost_per_side_bp"] = (float(10000*(mean_gross-1)/(mean_gross+1))
                                          if len(traded) else None)
    for bp in (0,30,50):
        cost = bp/10000
        always = frame.gross*(1-cost)/(1+cost)-1
        strategy = always.where(active,0.).where(always.notna())
        gains[str(bp)] = dict(strategy_vs_cash_bp=bootstrap(strategy*10000),
                              strategy_vs_always_long_bp=bootstrap((strategy-always)*10000),
                              always_long_mean_bp=float(always.mean()*10000))
    return gains


def main():
    require_review_complete(BASE,read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"btc_hourly_raw_inputs.json").read_bytes()
    quality = json.loads((OUT/"INPUT_QUALITY.json").read_text())
    if sha256(raw).hexdigest() != quality["input_sha256"]:
        raise ValueError("Bitstamp input digest mismatch")
    data = json.loads(raw)
    original = pairs(data["historical"],HISTORICAL)
    clean = original.dropna()
    fit = sm.OLS(clean.y,sm.add_constant(clean.x)).fit(cov_type="HAC",cov_kwds={"maxlags":7})
    h01 = dict(n=len(clean),nominal=len(original),intercept=float(fit.params["const"]),
               slope=float(fit.params["x"]),slope_ci95=fit.conf_int().loc["x"].tolist(),
               adjusted_r2_pct=float(fit.rsquared_adj*100), historical_mean=float(clean.y.mean()))
    h01["direction"] = h01["n"]/h01["nominal"]>=.9 and h01["slope_ci95"][0]>0
    modern = pairs(data["modern"],MODERN)
    modern["historical_mean"] = h01["historical_mean"]
    modern["prediction"] = h01["intercept"]+h01["slope"]*modern.x
    modern["gross"] = gross_proxy(modern,data["minute_marks"])
    pooled,early,late = (compare(frame) for frame in (
        modern,modern.loc[:"2023-06-30"],modern.loc["2023-07-01":]))
    covered = all(item["n"]/item["nominal"]>=.9 for segment in (early,late)
                  for item in (segment["forecast_vs_mean"],segment["50"]["strategy_vs_cash_bp"]))
    advance = h01["direction"] and covered and pooled["forecast_vs_mean"]["ci95"][0]>0 and all(
        segment["forecast_vs_mean"]["mean"]>0 and segment["50"]["strategy_vs_cash_bp"]["mean"]>0
        for segment in (early,late)) and all(
        pooled["50"][k]["ci95"][0]>0 for k in ("strategy_vs_cash_bp","strategy_vs_always_long_bp"))
    output = dict(input_sha256=quality["input_sha256"],h01=h01,m01=dict(pooled=pooled,
                  early=early,late=late,coverage_pass=covered,advance=advance))
    (OUT/"RESULTS.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
