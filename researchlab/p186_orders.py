"""Publication-lagged original-author NO/S and forward log-return labels."""
import numpy as np
import pandas as pd


def pairs(original, monthly, horizon, last='2009-12'):
    if horizon not in (1, 3, 12):
        raise ValueError('Unregistered horizon')
    for s in [original, monthly]:
        if not s.index.equals(pd.period_range(s.index[0], s.index[-1], freq='M')):
            raise ValueError('Missing/duplicate months')
        if not np.isfinite(s.to_numpy()).all():
            raise ValueError('Missing inputs')
    formation = pd.period_range(original.index[0] + 1,
                                min(original.index[-1] + 1, pd.Period(last, freq='M') - horizon), freq='M')
    x = original.reindex(formation - 1).to_numpy()
    y = np.array([monthly.reindex(pd.period_range(t+1, t+horizon, freq='M')).sum(min_count=horizon)
                  for t in formation])
    if not np.isfinite(y).all():
        raise ValueError('Incomplete forward return label')
    return pd.DataFrame({'x': x, 'y': y}, index=formation)
