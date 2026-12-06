"""Reconstruct Johnson's registered Table 4B one-month futures comparison."""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
import statsmodels.api as sm

from researchlab.research_review import read_records, require_review_complete

BASE = Path("research/replication_first")
OUT = BASE/"vix_slope_audit"
CURVE_END, RETURNS_END = "2013-08-29", "2013-09-03"


def load_file(filename, names, end):
    with urlopen("https://www.travislakejohnson.com/"+filename, timeout=20) as response:
        raw = response.read()
    dates, rows = [], []
    for row in csv.reader(io.StringIO(raw.decode("utf-8-sig"))):
        if not row or len(row[0]) != 8 or not row[0].isascii() or not row[0].isdigit():
            continue
        day = datetime.strptime(row[0], "%Y%m%d").date().isoformat()
        if day > "2019-06-28":
            raise ValueError("Author file exceeds its audited date bound")
        if day <= end:
            dates.append(day)
            rows.append(row[1:len(names)+1])
    if dates != sorted(set(dates)):
        raise ValueError("Unsorted or duplicate author dates")
    values = pd.DataFrame(rows, index=pd.to_datetime(dates), columns=names).astype(float)
    if not np.isfinite(values).all().all():
        raise ValueError("Missing or non-finite registered inputs")
    return values, hashlib.sha256(raw).hexdigest()


def regression(y, factors):
    X = sm.add_constant(factors, has_constant="add")
    fit = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 10})
    leverage = fit.get_influence().hat_matrix_diag
    deleted = np.asarray(fit.resid)/(1-leverage)
    errors = []
    for index in (0, len(y)//2, len(y)-1):
        keep = np.arange(len(y)) != index
        beta = np.linalg.lstsq(X.iloc[keep], y.iloc[keep], rcond=None)[0]
        direct = y.iloc[index] - X.iloc[index] @ beta
        errors.append(abs(direct-deleted[index]))
    if max(errors) > 1e-8:
        raise ValueError("Deleted residual verification failed")
    null = (y-y.mean())*len(y)/(len(y)-1)
    return dict(coefficients_bp=fit.params.to_dict(), slope_se_bp=float(fit.bse["PC2"]),
                slope_ci95_bp=fit.conf_int().loc["PC2"].tolist(),
                adjusted_r2_pct=100*fit.rsquared_adj,
                loo_r2_pct=100*(1-np.sum(deleted**2)/np.sum(null**2)),
                max_loo_refit_error_bp=max(errors))


def main():
    require_review_complete(BASE, read_records(BASE/"cycles.jsonl"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        curve_task = pool.submit(load_file, "vixts.csv", ["1","2","3","6","9","12"], RETURNS_END)
        futures, futures_hash = load_file("vixfut_ret.csv", ["next_return_pct"], RETURNS_END)
        curve, curve_hash = curve_task.result()
    train = curve.loc[:CURVE_END]
    if len(train) != 4445 or len(futures) != 2375 or (curve <= 0).any().any():
        raise ValueError("Unexpected basis coverage or invalid curve levels")
    if not futures.index.isin(curve.index).all():
        raise ValueError("Return date missing from curve session calendar")
    predecessor = pd.Series(curve.index, index=curve.index).shift().loc[futures.index]
    if predecessor.isna().any() or not (predecessor.to_numpy() < futures.index).all():
        raise ValueError("Invalid forecast alignment")
    axis_gap = (futures.index-predecessor.to_numpy()).days
    if axis_gap.min() < 1 or axis_gap.max() > 5:
        raise ValueError("Unexpected curve calendar gap")
    eigenvalues, vectors = np.linalg.eigh(train.cov())
    eigenvalues, vectors = eigenvalues[::-1], vectors[:, ::-1]
    if vectors[-1, 1] < 0:
        vectors[:, 1] *= -1
    pcs = pd.DataFrame(((curve-train.mean()) @ vectors).to_numpy()/np.sqrt(eigenvalues),
                       index=curve.index, columns=[f"PC{i}" for i in range(1,7)])
    aligned = pcs.loc[predecessor.to_numpy()].set_axis(futures.index)
    y = futures["next_return_pct"]*100
    results = {}
    for label, end in (("primary", RETURNS_END), ("cutoff_sensitivity", CURVE_END)):
        factors = aligned.loc[:end]
        target = y.loc[:end]
        results[label] = dict(n=len(target), first_return=str(target.index[0].date()),
                              last_return=str(target.index[-1].date()),
                              six_pc=regression(target, factors),
                              slope_only=regression(target, factors[["PC2"]]))
    full = results["primary"]["six_pc"]
    reduced = results["primary"]["slope_only"]
    direction = bool(full["coefficients_bp"]["PC2"] < 0 and full["slope_ci95_bp"][1] < 0)
    results.update(direction_reproduced=direction, magnitude_agrees=bool(
        direction and abs(full["coefficients_bp"]["PC2"]+30.94) <= 10.89
        and abs(reduced["adjusted_r2_pct"]-.63) <= .25),
        curve_fit_rows=len(train), pc2_loadings=vectors[:,1].tolist(),
        pc2_variance_share=eigenvalues[1]/eigenvalues.sum(),
        last_predictor=str(predecessor.iloc[-1].date()), max_alignment_gap_days=int(axis_gap.max()),
        source_sha256={"vixts.csv":curve_hash,"vixfut_ret.csv":futures_hash})
    (OUT/"RESULTS.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
