"""Score the frozen VIX slope native persistence and listed-product transfers."""
from hashlib import sha256
import json

import numpy as np
import pandas as pd

from researchlab.research_review import read_records, require_review_complete
from researchlab.vix_slope_score import BASE, CURVE_END, OUT, RETURNS_END, regression


def interval(values):
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(675)
    starts = rng.integers(len(values), size=(10000, (len(values)+19)//20))
    indices = ((starts[..., None]+np.arange(20)) % len(values)).reshape(10000, -1)
    samples = values[indices[:, :len(values)]]
    counts = np.isfinite(samples).sum(axis=1)
    means = np.nansum(samples[counts > 0], axis=1)/counts[counts > 0]
    return np.quantile(means, [.025,.975]).tolist()


def check(returns, early_end):
    full = returns.dropna()
    delta = (returns.y-returns.mean_forecast)**2-(returns.y-returns.slope_forecast)**2
    early, late = delta.loc[:early_end], delta.loc[delta.index > early_end]
    return dict(n=len(full), early_n=int(early.count()), late_n=int(late.count()),
                pooled_mse_improvement_bp2=float(delta.mean()), ci95_bp2=interval(delta),
                early_mse_improvement_bp2=float(early.mean()),
                late_mse_improvement_bp2=float(late.mean()),
                mse_mean_bp2=float(((full.y-full.mean_forecast)**2).mean()),
                mse_slope_bp2=float(((full.y-full.slope_forecast)**2).mean()),
                conditional=regression(full.y, full[["PC2"]]))


def dated(mapping):
    frame = pd.DataFrame.from_dict(mapping, orient="index").sort_index()
    frame.index = pd.to_datetime(frame.index)
    return frame


def slope(curve):
    fit = curve.loc[:CURVE_END]
    eig, vec = np.linalg.eigh(fit.cov())
    loading = vec[:,-2]*np.sign(vec[-1,-2])
    return (curve-fit.mean()) @ loading/np.sqrt(eig[-2])


def native(data, pc):
    target = dated(data["futures"]).next_return_pct*100
    frame = pd.DataFrame(dict(y=target, PC2=pc.shift().reindex(target.index)))
    if frame.isna().any().any():
        raise ValueError("Native futures date alignment failed")
    history = frame.loc[:RETURNS_END]
    future = frame.loc["2014-01-01":].copy()
    fit = np.polyfit(history.PC2, history.y, 1)
    future["slope_forecast"] = np.polyval(fit, future.PC2)
    future["mean_forecast"] = history.y.mean()
    return check(future, pd.Timestamp("2015-12-31"))


def transfer(data, pc):
    dates = pd.DatetimeIndex(data["sessions"])
    midpoints = []
    for day in data["sessions"]:
        tick = data["quotes"][day]
        if tick is None:
            midpoints.append(np.nan)
            continue
        factor = np.prod([ratio for split,ratio in data["split_factors"].items() if day < split])
        midpoints.append((tick["bid"]+tick["ask"])*factor/2)
    prices = pd.Series(midpoints, index=dates)
    frame = pd.DataFrame(dict(y=10000*(prices/prices.shift()-1),
                              PC2=pc.reindex(dates).shift(2)), index=dates)
    frame["signal_date"] = dates.to_series().shift(2)
    frame["mean_forecast"] = np.nan
    frame["slope_forecast"] = np.nan
    labels = frame.dropna(subset=["y","PC2"])
    for day, row in labels.iterrows():
        # Today's 09:31 exit precedes today's close, so same-date labels are mature.
        history = labels.loc[:row.signal_date]
        if len(history) >= 120:
            frame.loc[day,"mean_forecast"] = history.y.mean()
            frame.loc[day,"slope_forecast"] = np.polyval(np.polyfit(history.PC2, history.y, 1), row.PC2)
    first = frame.slope_forecast.first_valid_index()
    if first is None:
        raise ValueError("No mature VIXY forecasts")
    result = check(frame.loc[first:,["y","PC2","mean_forecast","slope_forecast"]],
                   pd.Timestamp("2017-12-31"))
    result["first_forecast_exit"] = str(first.date())
    result["advance"] = bool(result["n"] >= 600 and min(result["early_n"],result["late_n"]) >= 160
                             and result["ci95_bp2"][0] > 0
                             and min(result["early_mse_improvement_bp2"],
                                     result["late_mse_improvement_bp2"]) > 0
                             and result["conditional"]["coefficients_bp"]["PC2"] < 0)
    return result


def main():
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"transfer_raw_inputs.json").read_bytes()
    quality = json.loads((OUT/"INPUT_QUALITY.json").read_text())
    if sha256(raw).hexdigest() != quality["input_sha256"]:
        raise ValueError("Frozen transfer input hash mismatch")
    data = json.loads(raw)
    pc = slope(dated(data["curve"]))
    result = dict(input_sha256=quality["input_sha256"], n01=native(data, pc), m01=transfer(data, pc))
    (OUT/"TRANSFER_RESULTS.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
