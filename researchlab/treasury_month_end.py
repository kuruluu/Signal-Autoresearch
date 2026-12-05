"""Partial replication of the three-session Treasury month-end effect."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

DIRECTORY = Path("research/replication_first/treasury_month_end_audit")


def log_price(parameters, maturity):
    b0, b1, b2, b3, tau1, tau2 = parameters
    x, y = maturity / tau1, maturity / tau2
    first, second = -np.expm1(-x) / x, -np.expm1(-y) / y
    rate = b0 + b1 * first + b2 * (first - np.exp(-x)) + b3 * (second - np.exp(-y))
    return -maturity * rate / 100


def excess(curve, repo, dates):
    gaps = np.diff(dates.values).astype("timedelta64[D]").astype(int)
    return (log_price(curve.loc[dates[-1]], 10 - gaps.sum() / 365)
            - log_price(curve.loc[dates[0]], 10)
            - repo.loc[dates[:-1]].to_numpy() @ gaps / 36000)


def load():
    curve = pd.read_excel(DIRECTORY / "gsw_archive.xlsx", parse_dates=["Date"])
    curve = curve.set_index("Date").sort_index()
    raw = pd.read_excel(DIRECTORY / "repo_archive.xlsx", header=None)
    dates = pd.to_datetime(raw.iloc[:, 0].astype(str), format="mixed", errors="coerce")
    valid = dates.notna() & raw.iloc[:, 1].ne("No data")
    repo = pd.Series(pd.to_numeric(raw.loc[valid, 1]).to_numpy(), index=dates[valid])
    for frame in (curve, repo):
        if frame.index.has_duplicates or frame.index.max() >= pd.Timestamp("2024-01-01"):
            raise ValueError("Invalid date coverage")
        if not np.isfinite(frame.to_numpy()).all():
            raise ValueError("Invalid input values")
    if (curve[["TAU1", "TAU2"]] <= 0).any(axis=None):
        raise ValueError("Invalid curve decay")
    return curve, repo


def score(curve, repo):
    month_index = curve.index.to_period("M")
    rows, excluded = {}, []
    for month in pd.period_range("1998-03", "2017-12", freq="M"):
        dates = curve.index[month_index == month]
        prior = curve.index[month_index == month - 1][-1]
        if len(dates) < 10 or dates[0].day > 7 or dates[-1].day < 24:
            raise ValueError(f"Unexpected calendar at {month}")
        dates = dates.insert(0, prior)
        if not dates[:-1].isin(repo.index).all():
            excluded.append(str(month))
            continue
        rows[month] = [excess(curve, repo, dates[-4:]), excess(curve, repo, dates[:-3])]
    frame = pd.DataFrame.from_dict(rows, orient="index", columns=["late", "earlier"]) * 10000
    frame["difference"] = frame["late"] - frame["earlier"]
    count = len(frame)
    starts = np.random.default_rng(493).integers(count, size=(5000, (count + 5) // 6))
    indices = ((starts[..., None] + np.arange(6)) % count).reshape(5000, -1)[:, :count]
    draws = frame.to_numpy()[indices].mean(axis=1)
    intervals = np.quantile(draws, [0.025, 0.975], axis=0).T
    early = frame.index.year <= 2007
    return dict(
        months=count, excluded_months=excluded, mean_bp=frame.mean().to_dict(),
        standard_error_bp=(frame.std() / np.sqrt(count)).to_dict(),
        interval_bp=dict(zip(frame.columns, intervals.tolist())),
        late_positive_fraction=float((frame["late"] > 0).mean()),
        subperiod_bp={"1998-2007": frame.loc[early].mean().to_dict(),
                      "2008-2017": frame.loc[~early].mean().to_dict()},
        advance=bool(intervals[0, 0] > 0 and intervals[2, 0] > 0),
    )


if __name__ == "__main__":
    dates = pd.DatetimeIndex(["2017-12-22", "2017-12-26"])
    flat = pd.DataFrame([[4, 0, 0, 0, 1, 2]] * 2, index=dates)
    funding = pd.Series([3.0], index=dates[:1])
    assert np.isclose(excess(flat, funding, dates), 0.04 * 4 / 365 - 0.03 * 4 / 360)
    result = json.dumps(score(*load()), indent=2) + "\n"
    (DIRECTORY / "RESULTS.json").write_text(result, encoding="utf-8")
    print(result, end="")
