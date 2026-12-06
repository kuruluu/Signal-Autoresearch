"""Score registered sunshine diagnostics from frozen local inputs."""
import hashlib
import json
from datetime import date
from math import floor

import numpy as np

from researchlab.sunshine_capture import BASE, OUT
from researchlab.research_review import read_records, require_review_complete


def interval(x, y, contrast=False):
    n = len(y)
    rng = np.random.default_rng(607)
    estimates = []
    for _ in range(20):
        starts = rng.integers(n, size=(500, (n + 19)//20))
        ix = ((starts[:, :, None] + np.arange(20)) % n).reshape(500, -1)[:, :n]
        a, b = x[ix], y[ix]
        b = np.where(np.isfinite(a), b, np.nan)
        if contrast:
            estimates.extend(np.nanmean(np.where(a < 0, b, np.nan), axis=1)
                             - np.nanmean(np.where(a >= 0, b, np.nan), axis=1))
        else:
            centered = a - np.nanmean(a, axis=1, keepdims=True)
            estimates.extend(np.nansum(centered*b, axis=1) / np.nansum(centered**2, axis=1))
    return np.quantile(estimates, [.025, .975]).tolist()


def effect(x, y, contrast=False):
    keep = np.isfinite(x) & np.isfinite(y)
    x = np.where(keep, x, np.nan)
    y = np.where(keep, y, np.nan)
    result = dict(total=len(y), covered=int(keep.sum()), coverage=float(keep.mean()),
                  slope=float(np.polyfit(x[keep], y[keep], 1)[0]), slope_ci95=interval(x, y))
    if contrast:
        result["clearer_count"] = int((x < 0).sum())
        result["contrast"] = float(np.mean(y[x < 0])-np.mean(y[x >= 0]))
        result["contrast_ci95"] = interval(x, y, contrast=True)
    return result


def cagr(growth, n):
    return float(growth**(252/n)-1)


def replay(x, prices, cost):
    equity = 10000.0
    values = [equity]
    exposure, turnover = [], []
    for signal, (opening, close) in zip(x, prices, strict=True):
        shares = floor(equity/(opening*(1+cost))) if signal < 0 else 0
        exposure.append(shares*opening/equity)
        turnover.append(shares*(opening+close)/equity)
        equity += shares*(close*(1-cost)-opening*(1+cost))
        values.append(equity)
    daily = prices[:, 1]/prices[:, 0]-1
    values = np.array(values)
    net = cagr(values[-1]/values[0], len(x))
    matched = cagr(np.prod(1+np.mean(exposure)*daily), len(x))
    return dict(net_cagr=net, matched_gross_cagr=matched, excess_cagr=net-matched,
                unscaled_gross_cagr=cagr(np.prod(1+daily), len(x)),
                max_drawdown=float(np.min(values/np.maximum.accumulate(values)-1)),
                mean_exposure=float(np.mean(exposure)), annual_turnover=float(np.mean(turnover)*252))


def evaluate(inputs):
    cloud = {date.fromisoformat(k): v for k, v in inputs["cloud"].items()}
    hd = [date.fromisoformat(k) for k in inputs["historical"]]
    h = np.array([cloud.get(d, np.nan) for d in hd])
    weeks = np.array([d.isocalendar().week for d in hd])
    for w in sorted(set(weeks)):
        mask = weeks == w
        h[mask] -= np.nanmean(h[mask])
    hist = np.array(list(inputs["historical"].values()))
    returns = hist[1:]/hist[:-1]-1
    historical = {}
    for name, start, end in (("pooled", 1982, 1997), ("1982-1989", 1982, 1989),
                             ("1990-1997", 1990, 1997)):
        mask = np.array([start <= d.year <= end for d in hd[1:]])
        historical[name] = effect(h[1:][mask], returns[mask])
        historical[name]["coverage_pass"] = historical[name]["coverage"] >= .8
    md = [date.fromisoformat(k) for k in inputs["modern"]]
    pools = {}
    for d, value in cloud.items():
        pools.setdefault((d.year, d.isocalendar().week), []).append(value)
    residual = []
    for d in md:
        w = d.isocalendar().week
        history = [v for y in range(d.year-5, d.year) for shift in range(-2, 3)
                   for v in pools.get((y, (w+shift-1)%53+1), [])]
        residual.append(cloud[d]-np.mean(history) if d in cloud and len(history) >= 50 else np.nan)
    x = np.array(residual)
    prices = np.array(list(inputs["modern"].values()))
    y = prices[:, 1]/prices[:, 0]-1
    modern = {}
    for name, start, end in (("pooled", 2016, 2023), ("2016-2019", 2016, 2019),
                             ("2020-2023", 2020, 2023)):
        mask = np.array([start <= d.year <= end for d in md])
        modern[name] = effect(x[mask], y[mask], contrast=True)
        modern[name]["base"] = replay(x[mask], prices[mask], .0002)
        modern[name]["stress"] = replay(x[mask], prices[mask], .0005)
    subperiods = [modern[k] for k in ("2016-2019", "2020-2023")]
    advance = all(r["coverage"] >= .9 and r["slope"] < 0 and r["stress"]["excess_cagr"] > 0
                  for r in subperiods) and modern["pooled"]["slope_ci95"][1] < 0
    return dict(historical=historical, modern=modern, advance=bool(advance))


if __name__ == "__main__":
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    raw = (OUT/"sunshine_raw_join_inputs.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != json.loads((OUT/"INPUT_QUALITY.json").read_text())["input_sha256"]:
        raise ValueError("Weather test inputs diverge from frozen digest")
    result = dict(input_sha256=digest, **evaluate(json.loads(raw)))
    payload = json.dumps(result, indent=2, allow_nan=False) + "\n"
    (OUT/"RESULTS.json").write_text(payload, encoding="utf-8")
    print(payload)
