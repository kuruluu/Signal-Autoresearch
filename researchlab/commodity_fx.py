"""Score the registered quarterly commodity-currency proxy forecast."""
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

START, END = "1992-01-01", "2023-12-31"
FX = ["DEXUSAL", "DEXCAUS", "DEXUSNZ", "DEXSFUS"]
INDEX = "PALLFNFINDEXM"


def load(series):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd={START}&coed={END}"
    with urlopen(url, timeout=20) as response:
        data = pd.read_csv(io.BytesIO(response.read()), parse_dates=["observation_date"])
    dates = data["observation_date"]
    if dates.empty or dates.duplicated().any() or not dates.between(START, END).all():
        raise ValueError(f"Invalid date coverage: {series}")
    values = pd.to_numeric(data.set_index("observation_date")[series], errors="raise")
    if not np.isfinite(values.dropna()).all() or (values.dropna() <= 0).any():
        raise ValueError(f"Invalid price levels: {series}")
    return values.sort_index()


def panel():
    with ThreadPoolExecutor(max_workers=5) as pool:
        *fx, commodity = pool.map(load, [*FX, INDEX])
    daily = pd.concat(fx, axis=1).dropna()
    last = daily.groupby(daily.index.to_period("Q")).tail(1)
    quarters = pd.period_range("1992Q1", "2023Q4", freq="Q")
    date_gap = (last.index.to_period("Q").to_timestamp(how="end").normalize() - last.index).days
    months = commodity.index.to_period("M")
    expected_months = pd.period_range("1992-01", "2023-12", freq="M")
    if (not last.index.to_period("Q").equals(quarters) or np.any(date_gap > 7)
            or not months.equals(expected_months) or commodity.isna().any()):
        raise ValueError("Incomplete quarter or stale jointly observed FX rate")
    log_fx = np.log(last)
    log_fx[["DEXCAUS", "DEXSFUS"]] *= -1
    log_fx.index = quarters
    levels = commodity.groupby(commodity.index.to_period("Q")).mean()
    growth = np.log(levels).diff()
    return pd.DataFrame({
        "fx": log_fx.diff().mean(axis=1),
        "lag": growth.shift(1),
        "target": growth.shift(-1),
    })


def score(data):
    periods = pd.period_range("2005Q1", "2023Q3", freq="Q")
    losses = []
    for origin in periods:
        train = data.loc[:origin - 2].dropna()
        row = data.loc[[origin]]
        if len(train) < 40 or train.index[-1] != origin - 2 or row.isna().any(axis=None):
            raise ValueError(f"Invalid training or forecast alignment at {origin}")
        errors = []
        for columns in (["lag"], ["lag", "fx"]):
            fit = np.column_stack((np.ones(len(train)), train[columns].to_numpy()))
            coefficients = np.linalg.lstsq(fit, train["target"], rcond=None)[0]
            forecast = np.r_[1.0, row[columns].iloc[0].to_numpy()] @ coefficients
            errors.append(float((row["target"].iloc[0] - forecast) ** 2))
        errors.append(float((row["target"].iloc[0] - train["target"].mean()) ** 2))
        losses.append(errors)
    errors = np.array(losses)
    count = len(errors)
    starts = np.random.default_rng(481).integers(count, size=(5000, (count + 3) // 4))
    blocks = ((starts[..., None] + np.arange(4)) % count).reshape(5000, -1)[:, :count]
    means = errors[blocks, :2].mean(axis=1)
    interval = np.quantile(100 * (1 - means[:, 1] / means[:, 0]), [0.025, 0.975])
    mse = errors.mean(axis=0)
    early = periods.year <= 2013
    subperiods = [float(100 * (1 - group[:, 1].mean() / group[:, 0].mean()))
                  for group in (errors[early], errors[~early])]
    return {
        "origins": count,
        "mse": dict(zip(["benchmark", "candidate", "historical_mean"], mse.tolist())),
        "improvement_pct": float(100 * (1 - mse[1] / mse[0])),
        "interval_pct": interval.tolist(),
        "subperiod_pct": dict(zip(["2005-2013", "2014-2023"], subperiods)),
        "advance": bool(interval[0] > 0 and min(subperiods) > 0),
        "source_range": [START, END],
        "commodity_vintage": "revised",
    }


if __name__ == "__main__":
    result = json.dumps(score(panel()), indent=2) + "\n"
    Path("research/replication_first/commodity_fx_audit/RESULTS.json").write_text(
        result, encoding="utf-8"
    )
    print(result, end="")
