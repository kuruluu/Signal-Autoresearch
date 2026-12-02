"""Prior-only quality hedge of SMB, distinct from explanatory alpha."""
import numpy as np
import pandas as pd
CONTROLS=['MKT','lagMKT','HMLFF','UMD']

def prepare(panel):
    if not isinstance(panel.index,pd.PeriodIndex) or panel.index.freqstr!='M' or panel.index.has_duplicates:
        raise ValueError('Monthly unique index required')
    if not panel.index.equals(pd.period_range(panel.index.min(),panel.index.max(),freq='M')):
        raise ValueError('Incomplete calendar')
    if not np.isfinite(panel[['SMB','MKT','HMLFF','UMD','QMJ']].to_numpy()).all():
        raise ValueError('Invalid factor')
    p=panel.copy();p['lagMKT']=p.MKT.shift(1)
    return p

def fit(panel,quality=True):
    columns=CONTROLS+(['QMJ'] if quality else [])
    a=np.column_stack([np.ones(len(panel)),panel[columns].to_numpy()])
    if np.linalg.matrix_rank(a)!=a.shape[1]:raise ValueError('Unidentified coefficients')
    return np.linalg.lstsq(a,panel.SMB.to_numpy(),rcond=None)[0]

def evaluate(prepared):
    # June1957 is retained solely to construct July's lagged market control.
    p=prepared.loc['1957-07':]
    if not np.isfinite(p[['SMB']+CONTROLS+['QMJ']].to_numpy()).all():raise ValueError('Missing regression inputs')
    rows=[]
    for i in range(60,len(p)):
        train=p.iloc[i-60:i];q=fit(train)[-1];r=p.iloc[i]
        incremental=-q*r.QMJ
        rows.append({'month':p.index[i],'training_start':str(train.index[0]),'training_end':str(train.index[-1]),'q':q,'hedge_weight':-q,'control':r.SMB,'incremental':incremental,'strategy':r.SMB+incremental})
    return pd.DataFrame(rows).set_index('month')
