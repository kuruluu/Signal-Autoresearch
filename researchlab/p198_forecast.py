import numpy as np
import pandas as pd
from .p198_industry import INDUSTRIES


def prepare(f):
    f=f.iloc[:816].copy()
    f.index=pd.DatetimeIndex(pd.to_datetime(dict(year=f.Year.astype(int),month=f.Month.astype(int),day=1))).to_period('M')
    if not f.index.equals(pd.period_range('1946-01','2013-12',freq='M')):raise ValueError('Invalid source calendar')
    rf=f.tbl_monthly;market=f.vwretd-rf
    controls=pd.concat([market.shift(1).rename('lag_market'),f[['infl','DSPR','DP','mktvol']].shift(2)],axis=1)
    industries=f[INDUSTRIES+['Rlest']].sub(rf,axis=0).shift(1)
    return market.loc['1972-02':],controls.loc['1972-02':],industries.loc['1972-02':]


def forecasts(y,controls,industries):
    if not y.index.equals(controls.index) or not y.index.equals(industries.index):raise ValueError('Mismatched calendars')
    a=y.to_numpy();c=np.c_[np.ones(len(y)),controls.to_numpy()];z=industries.to_numpy()
    if not all(np.isfinite(v).all() for v in [a,c,z]):raise ValueError('Nonfinite input')
    rows=[]
    for i in range(120,len(y)):
        if np.linalg.matrix_rank(c[:i])!=c.shape[1]:raise ValueError('Unidentified controls')
        base=float(c[i]@np.linalg.lstsq(c[:i],a[:i],rcond=None)[0]);pred=[]
        for j in range(z.shape[1]):
            x=np.c_[c,z[:,j]]
            if np.linalg.matrix_rank(x[:i])!=x.shape[1]:raise ValueError('Unidentified industry')
            pred.append(float(x[i]@np.linalg.lstsq(x[:i],a[:i],rcond=None)[0]))
        rows.append((y.index[i],a[i],base,float(a[:i].mean()),float(np.mean(pred)),*pred))
    return pd.DataFrame(rows,columns=['month','actual','controls','mean','ensemble']+[f'industry_{j}' for j in range(z.shape[1])]).set_index('month')
