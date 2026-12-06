"""Score the registered commodity-currency forecasts on frozen inputs."""
import hashlib
import json

import numpy as np
import pandas as pd

from researchlab.commodity_currency_capture import BASE, END, OUT
from researchlab.research_review import read_records, require_review_complete


def period_last(values, frequency):
    values = values.sort_index()
    return values.groupby(pd.PeriodIndex(values.index, freq=frequency)).last()


def historical(data):
    fx = pd.concat([pd.Series(data[key]) for key in ("hist_aud", "hist_nzd")],
                   axis=1).dropna()
    feature = np.log(period_last(fx, "Q")).diff().mean(axis=1)
    levels = pd.Series(data["imf"])
    groups = levels.groupby(pd.PeriodIndex(levels.index, freq="Q"))
    growth = np.log(groups.mean().where(groups.count() == 3)).diff()
    return pd.DataFrame(dict(fx=feature, ar=growth.shift(1), target=growth.shift(-1)))


def modern(data, events):
    opens = pd.DataFrame(data["funds"]).sort_index()
    for day, event in events.items():
        opens.loc[day:, "DBB"] *= event["intended_jump"]/event["vendor_jump"]
    months = pd.PeriodIndex(opens.index, freq="M")
    first = opens.groupby(months).first()
    gross = (first.shift(-2)/first.shift(-1)).mean(axis=1, skipna=False)
    first_dates = pd.Series(opens.index, index=opens.index).groupby(months).first()
    quotes = pd.DataFrame.from_dict(data["boc"], orient="index")
    monthly = period_last(quotes, "M")
    feature = np.log(monthly.iloc[:, :2].div(monthly[2], axis=0)).diff().mean(axis=1)
    signals = period_last(pd.Series(quotes.index, index=quotes.index), "M")
    frame = pd.DataFrame(dict(fx=feature, target=np.log(gross), end=first_dates.shift(-2),
                              signal=signals))
    for period, row in frame.iterrows():
        known = frame.loc[(frame.end <= row.signal), "target"].dropna()
        if len(known):
            frame.loc[period, "ar"] = known.iloc[-1]
    return frame


def forecasts(frame, minimum, modern_mode):
    rows = {}
    complete = frame.dropna(subset=["fx", "ar", "target"])
    for period, row in complete.iterrows():
        if modern_mode:
            known = complete.loc[complete.end <= row.signal]
        else:
            known = complete.loc[complete.index <= period-2]
        if len(known) < minimum:
            continue
        output = dict(target=row.target, zero=0., mean=known.target.mean(), training=len(known))
        for label, keys in (("ar", ["ar"]), ("fx", ["ar", "fx"])):
            design = np.column_stack((np.ones(len(known)), known[keys]))
            beta = np.linalg.lstsq(design, known.target, rcond=None)[0]
            output[label] = float(np.r_[1., row[keys].to_numpy(dtype=float)] @ beta)
        output["fx_slope"] = beta[-1]
        rows[period] = output
    return pd.DataFrame.from_dict(rows, orient="index").sort_index()


def score(rows, start, end, economics=False):
    index = pd.period_range(start, end, freq=rows.index.freq)
    rows = rows.reindex(index)
    losses = rows[["zero", "mean", "ar", "fx"]].sub(rows.target, axis=0)**2
    rng = np.random.default_rng(656)
    starts = rng.integers(len(index), size=(10000, (len(index)+5)//6))
    draws = ((starts[..., None]+np.arange(6)) % len(index)).reshape(10000, -1)[:, :len(index)]
    result = dict(n=int(rows.target.count()), mse=losses.mean().to_dict(),
                  positive_fx_slopes=int(rows.fx_slope.gt(0).sum()), comparisons={})
    for baseline in ("zero", "mean", "ar"):
        delta = (losses[baseline]-losses.fx).to_numpy()
        sampled = delta[draws]
        counts = np.isfinite(sampled).sum(axis=1)
        means = np.nansum(sampled[counts > 0], axis=1)/counts[counts > 0]
        result["comparisons"][baseline] = dict(
            mse_improvement=float(np.nanmean(delta)), ci95=np.quantile(means, [.025,.975]).tolist())
    if economics:
        gross = np.exp(rows.target.dropna())
        result["economics"] = {}
        for cost in (.001, .0025):
            returns = (gross*(1-cost)/(1+cost)-1)
            fx = returns.where(rows.fx > 0, 0.)
            ar = returns.where(rows.ar > 0, 0.)
            result["economics"][str(cost)] = dict(fx_mean=fx.mean(), ar_mean=ar.mean(),
                                                  increment=(fx-ar).mean())
    return result


def main():
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"fx_commodity_raw_inputs.json").read_bytes()
    correction = json.loads((OUT/"DBB_RECONCILIATION.json").read_text())
    if hashlib.sha256(raw).hexdigest() != correction["input_sha256"]:
        raise ValueError("Frozen input digest mismatch")
    data = json.loads(raw)
    if any(day > END for day in data["calendar"]):
        raise ValueError("Calendar exceeds registered endpoint")
    hist = forecasts(historical(data), 40, False)
    current = forecasts(modern(data, correction["events"]), 30, True)
    results = dict(
        h01={label: score(hist, start, end) for label, start, end in (
            ("all", "2003Q1", "2023Q3"), ("early", "2003Q1", "2012Q4"),
            ("late", "2013Q1", "2023Q3"))},
        m01={label: score(current, start, end, True) for label, start, end in (
            ("all", str(current.index.min()), "2023-10"),
            ("early", str(current.index.min()), "2020-12"), ("late", "2021-01", "2023-10"))},
    )
    pooled, early, late = (results["m01"][label] for label in ("all", "early", "late"))
    results["m01"]["advance"] = (
        pooled["n"] >= 40 and min(early["n"], late["n"]) >= 8
        and all(pooled["comparisons"][k]["ci95"][0] > 0 for k in ("mean", "ar"))
        and min(s["comparisons"]["ar"]["mse_improvement"] for s in (early, late)) > 0
        and pooled["economics"]["0.0025"]["increment"] > 0)
    (OUT/"FORECAST_RESULTS.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
