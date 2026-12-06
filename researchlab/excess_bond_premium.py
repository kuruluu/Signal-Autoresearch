"""Score the registered historical excess bond premium macro diagnostic."""
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

DIRECTORY = Path("research/replication_first/excess_bond_premium_audit")
SERIES = ["IPMANSICS","FEDFUNDS","CPIAUCSL","GS10","TB3MS"]
EXPECTED = pd.period_range("1972-01", "2016-03", freq="M")


def fetch(series):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}&cosd=1972-01-01&coed=2016-03-31"
    with urlopen(url, timeout=15) as source:
        raw = pd.read_csv(io.BytesIO(source.read()))
    index = pd.PeriodIndex(raw["observation_date"], freq="M")
    values = pd.Series(pd.to_numeric(raw[series]).to_numpy(), index=index, name=series)
    if not index.equals(EXPECTED) or not np.isfinite(values).all():
        raise ValueError(f"Invalid FRED coverage: {series}")
    return values


def make_panel(macro, bond):
    if (macro[["IPMANSICS","CPIAUCSL"]] <= 0).any(axis=None):
        raise ValueError("Cannot log nonpositive series")
    production = 100 * np.log(macro["IPMANSICS"])
    cpi = 100 * np.log(macro["CPIAUCSL"])
    features = pd.DataFrame({
        "manufacturing": production.diff(12),
        "term": macro["GS10"] - macro["TB3MS"],
        "real_rate": macro["FEDFUNDS"] - cpi.diff(12),
        "spread": bond["gz_spread_bp"],
        "ebp": bond["ebp_bp"],
    }).shift(1)
    features["growth"] = production.shift(-12) - production
    return features


def score(data):
    dates = pd.period_range("1988-01","2015-03",freq="M")
    errors, slopes, samples = [], [], []
    features = ["manufacturing","term","real_rate","spread","ebp"]
    for origin in dates:
        training = data.loc[:origin-13].dropna()
        if len(training) < 120 or training.index[-1] + 12 >= origin:
            raise ValueError(f"Training history or timing invalid at {origin}")
        x = np.column_stack((np.ones(len(training)),training[features]))
        y = training["growth"].to_numpy()
        row = data.loc[origin]
        predictors = np.r_[1.0,row[features].to_numpy()]
        err = []
        for width in (5,6):
            fit = np.linalg.lstsq(x[:,:width],y,rcond=None)[0]
            err.append((row["growth"] - predictors[:width] @ fit) ** 2)
        errors.append(err)
        slopes.append(fit[-1])
        samples.append(len(training))
    errors = np.asarray(errors)
    if not np.isfinite(errors).all():
        raise ValueError("Unscorable forecast")
    count = len(dates)
    starts = np.random.default_rng(578).integers(count,size=(5000,(count+11)//12))
    indices = ((starts[...,None]+np.arange(12))%count).reshape(5000,-1)[:,:count]
    mse = errors.mean(axis=0)
    boot = errors[indices].mean(axis=1)
    interval = np.quantile(100*(1-boot[:,1]/boot[:,0]),[0.025,0.975])
    median = float(np.median(slopes))
    return dict(origins=count, training_count_range=[min(samples),max(samples)], mse=mse.tolist(),
                improvement_pct=float(100*(1-mse[1]/mse[0])), interval_pct=interval.tolist(),
                median_ebp_slope_per_bp=median, negative_slope_count=int(np.sum(np.array(slopes)<0)),
                advance=bool(interval[0]>0 and median<0))


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=5) as pool:
        macro = pd.concat(pool.map(fetch,SERIES),axis=1)
    bond = pd.read_csv(DIRECTORY/"fed_2016_raw_snapshot.csv")
    bond.index = pd.PeriodIndex(bond.pop("month"),freq="M")
    if not bond.index.equals(pd.period_range("1973-01","2016-03",freq="M")):
        raise ValueError("Incomplete Fed snapshot")
    result=json.dumps(score(make_panel(macro,bond)),indent=2)+"\n"
    (DIRECTORY/"RESULTS.json").write_text(result,encoding="utf-8")
    print(result,end="")
