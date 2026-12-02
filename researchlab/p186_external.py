"""External orders forecast with release lag and matured multi-month labels."""
import numpy as np
import pandas as pd


def forecast(cohorts, monthly, horizon, start='1958-03', first='1979-12'):
    idx = monthly.index
    if not idx.equals(pd.period_range(idx[0], idx[-1], freq='M')) or not np.isfinite(monthly).all():
        raise ValueError('Invalid monthly target')
    labels = pd.concat([monthly.shift(-j) for j in range(1, horizon+1)], axis=1).sum(axis=1, min_count=horizon)
    rows = []
    for i, t in enumerate(idx):
        if t < pd.Period(first, freq='M') or i+horizon >= len(idx):
            continue
        js = np.flatnonzero((idx>=pd.Period(start, freq='M')) & (np.arange(len(idx))+horizon<=i))
        if len(js)<240:
            raise ValueError('Insufficient matured labels')
        cohort = t-1
        references = idx[js]-1
        xx = cohorts.loc[references, cohort].to_numpy(float)
        current = float(cohorts.loc[t-1, cohort])
        yy = labels.iloc[js].to_numpy(float)
        if not np.isfinite(xx).all() or not np.isfinite(current) or not np.isfinite(yy).all():
            raise ValueError('Missing registered inputs')
        design = np.column_stack([np.ones(len(xx)), xx])
        if np.linalg.matrix_rank(design)!=2:
            raise ValueError('Unidentified slope')
        a, b = np.linalg.lstsq(design, yy, rcond=None)[0]
        rows.append((t, labels.iloc[i], a+b*current, yy.mean(), str(cohort), str(idx[js[-1]]+horizon), len(js)))
    return pd.DataFrame(rows, columns=['formation','actual','forecast','mean','cohort','last_training_end','training_n']).set_index('formation')
