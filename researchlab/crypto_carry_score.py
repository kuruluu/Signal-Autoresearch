"""Score the registered expanding-window BTC basis transfer."""
import json

import numpy as np
import pandas as pd

from researchlab.crypto_carry_capture import DIRECTORY, END, START

HORIZON = pd.Timedelta(days=90)


def panel(data):
    spot = pd.Series(data["spot"], dtype=float)
    spot.index = pd.to_datetime(spot.index, utc=True)
    if spot.index.has_duplicates or spot.index.min() <= START or spot.index.max() > END:
        raise ValueError("Invalid spot close timestamps")
    spot = np.log(spot.reindex(pd.date_range(START + pd.Timedelta(days=1), END, freq="D")))
    daily = spot.diff()
    features = pd.DataFrame(data["observations"]).set_index("timestamp")
    features.index = pd.to_datetime(features.index, utc=True)
    if features.index.has_duplicates or not features["days"].between(14, 110).all():
        raise ValueError("Invalid maturity or duplicated origin")
    features["momentum"] = spot.diff(30)
    features["volatility"] = daily.rolling(30).std()
    features["maturity"] = np.log(features["days"])
    features["basis"] = (np.log(features["future_close"]) - spot) * 365 / features["days"]
    # The trailing window at t+90 consists of returns at t+1 through t+90.
    features["skew"] = daily.rolling(90).skew().shift(-90)
    features["return"] = spot.shift(-90) - spot
    return features.drop(columns=["days", "future_close", "symbol"]).sort_index()


def score(data):
    frame = panel(data)
    dates = pd.date_range("2022-04-04", "2023-10-02", freq="W-MON", tz="UTC")
    columns = ["momentum", "volatility", "maturity", "basis"]
    targets = ["skew", "return"]
    errors = np.full((len(dates), 2, 2), np.nan)
    coefficients = []
    missing = []
    training_counts = []
    for i, at in enumerate(dates):
        train = frame.loc[:at-HORIZON].dropna()
        row = frame.reindex([at]).iloc[0]
        if row.isna().any() or len(train) < 35:
            missing.append(at.date().isoformat())
            continue
        if train.index[-1] + HORIZON > at or at + HORIZON >= END:
            raise ValueError("Invalid forecast timing")
        design = np.column_stack((np.ones(len(train)), train[columns]))
        origin = np.r_[1, row[columns].to_numpy(dtype=float)]
        for j, width in enumerate((4, 5)):
            fit = np.linalg.lstsq(design[:, :width], train[targets], rcond=None)[0]
            errors[i, j] = (row[targets].to_numpy(dtype=float) - origin[:width] @ fit) ** 2
        coefficients.append(fit[-1].tolist())
        training_counts.append(len(train))
    count = len(training_counts)
    if count < 60:
        raise ValueError(f"Insufficient common test origins: {count}")
    n = len(dates)
    starts = np.random.default_rng(529).integers(n, size=(5000, (n+12)//13))
    samples = ((starts[..., None] + np.arange(13)) % n).reshape(5000, -1)[:, :n]
    boot_mse = np.nanmean(errors[samples], axis=1)
    confidence = np.quantile(100 * (1 - boot_mse[:, 1] / boot_mse[:, 0]),
                             [0.025, 0.975], axis=0).T
    mse = np.nanmean(errors, axis=0)
    slopes = np.asarray(coefficients)
    stats = {}
    for i, target in enumerate(targets):
        stats[target] = dict(
            mse=mse[:, i].tolist(),
            improvement_pct=float(100 * (1 - mse[1, i] / mse[0, i])),
            interval_pct=confidence[i].tolist(),
            basis_negative_count=int((slopes[:, i] < 0).sum()),
            median_basis_coefficient=float(np.median(slopes[:, i])),
        )
    return dict(origins=count, missing=missing,
                training_count_range=[min(training_counts), max(training_counts)],
                outcomes=stats,
                advance=stats["skew"]["interval_pct"][0] > 0
                and stats["skew"]["median_basis_coefficient"] < 0)


if __name__ == "__main__":
    data = json.loads((DIRECTORY / "crypto_raw_panel.json").read_text())
    result = json.dumps(score(data), indent=2) + "\n"
    (DIRECTORY / "RESULTS.json").write_text(result, encoding="utf-8")
    print(result, end="")
