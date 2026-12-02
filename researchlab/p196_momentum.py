import numpy as np
import pandas as pd


def monthly(daily):
    if not np.isfinite(daily.to_numpy()).all() or (daily <= -1).any().any():
        raise ValueError('Invalid daily returns')
    return (1 + daily).groupby(daily.index.to_period('M')).prod() - 1


def cohorts(returns):
    a = returns.to_numpy()
    if a.shape[1] != 10 or not np.isfinite(a).all() or (a <= -1).any():
        raise ValueError('Invalid industry panel')
    if not returns.index.equals(pd.period_range(returns.index[0], returns.index[-1], freq='M')):
        raise ValueError('Missing month')
    active = []
    rows = []
    for i in range(6, len(a)):
        rank = np.argsort(-np.prod(1 + a[i-6:i], axis=0), kind='stable')
        w = np.zeros(10)
        w[rank[:2]] = .5
        w[rank[-2:]] = -.5
        active.append([w.copy(), w.copy(), 0])
        if len(active) == 6:
            rows.append((returns.index[i], np.mean([c[0] @ a[i] for c in active]),
                         np.mean([c[1] @ a[i] for c in active])))
        for c in active:
            c[0] *= 1 + a[i]
            c[2] += 1
        active = [c for c in active if c[2] < 6]
    return pd.DataFrame(rows, columns=['month', 'drift', 'reset']).set_index('month')
