"""Descriptive external disagreement effect with explicit complete labels."""
import numpy as np
import pandas as pd


def effect_pairs(x, monthly, horizon, first, last):
    if horizon not in (1, 6, 12, 24, 36):
        raise ValueError('Unregistered horizon')
    for s in (x, monthly):
        if not s.index.equals(pd.period_range(s.index[0], s.index[-1], freq='M')):
            raise ValueError('Calendar gap/duplicate')
    idx = pd.period_range(first, pd.Period(last, freq='M')-horizon, freq='M')
    xx = x.reindex(idx).to_numpy(float)
    yy = np.array([monthly.reindex(pd.period_range(t+1, t+horizon, freq='M')).sum(min_count=horizon) for t in idx])
    if not len(idx) or not np.isfinite(xx).all() or not np.isfinite(yy).all():
        raise ValueError('Missing predictor/label')
    return pd.DataFrame({'x':xx, 'y':yy}, index=idx)
