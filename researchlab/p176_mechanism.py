"""Registered aggregate-factor mechanism; no broker execution claims."""
import numpy as np
import pandas as pd

FACTORS=['MKT','SMB','HMLFF','UMD','BAB','QMJ']

def estimate(history):
    if len(history)<60: raise ValueError('Insufficient training history')
    a=history[FACTORS].to_numpy(float)
    y=(history.BRK-history.RF).to_numpy(float)
    beta=np.linalg.lstsq(np.column_stack([np.ones(len(y)),a[:,0]]),y,rcond=None)[0][1]
    active=y-beta*a[:,0]
    coef=np.linalg.lstsq(np.column_stack([np.ones(len(y)),a]),active,rcond=None)[0][1:]
    fitted=a@coef
    denominator=fitted.std(ddof=1)
    if not np.isfinite(denominator) or denominator<=1e-12:
        raise ValueError('Undefined active risk scale')
    scale=active.std(ddof=1)/denominator
    return beta,coef*scale

def evaluate(panel):
    if not isinstance(panel.index,pd.PeriodIndex) or panel.index.freqstr!='M':
        raise ValueError('Monthly period index required')
    if panel.index.has_duplicates or not panel.index.equals(pd.period_range(panel.index.min(),panel.index.max(),freq='M')):
        raise ValueError('Missing/duplicate/unordered months')
    if not np.isfinite(panel[FACTORS+['BRK','RF']].to_numpy()).all() or (panel.BRK<=-1).any() or (panel.RF<=-1).any():
        raise ValueError('Invalid inputs')
    rows=[]
    for i in range(60,len(panel)):
        beta,weights=estimate(panel.iloc[:i])
        row=panel.iloc[i]
        control=row.RF+beta*row.MKT
        active=float(row[FACTORS].to_numpy()@weights)
        rows.append({'month':panel.index[i],'training_end':str(panel.index[i-1]),'beta':beta,
                     'strategy':control+active,'control':control,'incremental':active,
                     'excess':control+active-row.RF,'BRK':row.BRK,
                     **dict(zip(['w_'+f for f in FACTORS],weights))})
    return pd.DataFrame(rows).set_index('month')
