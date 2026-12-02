"""Fixed Maio dispersion reconstruction and fully matured-label forecasts."""
import csv
import io
import numpy as np
import pandas as pd

EXCLUDED = (2, 69, 97, 98, 99)


def monthly_grid(text):
    section = text.split('Average Value Weighted Returns -- Monthly', 1)[1]
    section = section.split('Average Equal Weighted Returns -- Monthly', 1)[0]
    rows = [r for r in csv.reader(io.StringIO(section))
            if r and len(r[0].strip()) == 6 and r[0].strip().isdigit()]
    if not rows or any(len(r) != 101 for r in rows):
        raise ValueError('Expected monthly 100-column grid')
    index = pd.PeriodIndex([r[0].strip() for r in rows], freq='M')
    if not index.equals(pd.period_range(index[0], index[-1], freq='M')):
        raise ValueError('Calendar gap/duplicate')
    return pd.DataFrame([[float(v) for v in r[1:]] for r in rows], index=index)


def dispersion(grid):
    if grid.shape[1] != 100:
        raise ValueError('Expected 100 portfolios in native order')
    retained = grid.iloc[:, [i for i in range(100) if i not in EXCLUDED]]
    a = retained.to_numpy(dtype=float)
    if not np.isfinite(a).all() or np.isin(a, [-99.99, -999]).any():
        raise ValueError('Missing retained portfolio')
    return (retained / 100).std(axis=1, ddof=0).rolling(3, min_periods=3).mean()


def forward_target(monthly, horizon):
    if horizon < 1:
        raise ValueError('Positive horizon required')
    return pd.concat([monthly.shift(-j) for j in range(1, horizon + 1)], axis=1).sum(axis=1, min_count=horizon)


def forecasts(x, monthly, horizon, training_formation='1963-06'):
    if not x.index.equals(monthly.index):
        raise ValueError('Predictor/target calendars differ')
    if not x.index.equals(pd.period_range(x.index[0], x.index[-1], freq='M')):
        raise ValueError('Calendar gaps')
    target = forward_target(monthly, horizon)
    rows = []
    for i, t in enumerate(x.index):
        # A label formed at j matures at j+K, never at j+1 for K>1.
        eligible = ((x.index >= pd.Period(training_formation, freq='M')) &
                    (np.arange(len(x)) + horizon <= i) & x.notna() & target.notna())
        if eligible.sum() < 200 or not np.isfinite(x.iloc[i]):
            continue
        xx = x.loc[eligible].to_numpy(); yy = target.loc[eligible].to_numpy()
        b = np.linalg.lstsq(np.column_stack([np.ones(len(xx)), xx]), yy, rcond=None)[0]
        rows.append((t, target.iloc[i], b[0] + b[1] * x.iloc[i], yy.mean(),
                     str(x.index[eligible][-1] + horizon), int(eligible.sum())))
    return pd.DataFrame(rows, columns=['formation', 'actual', 'forecast', 'mean', 'last_training_end', 'training_n']).set_index('formation')
