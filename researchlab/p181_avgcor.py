"""Dated research-cohort monthly average-correlation forecast."""
import numpy as np
import pandas as pd

def forecast(cohorts,target):
    ix=target.index
    if not isinstance(ix,pd.PeriodIndex) or ix.freqstr!='M' or ix.has_duplicates or not ix.equals(pd.period_range(ix.min(),ix.max(),freq='M')):
        raise ValueError('Incomplete target calendar')
    if not np.isfinite(target.to_numpy()).all():raise ValueError('Invalid target')
    rows=[]
    for i in range(240,len(ix)-1):
        t=ix[i]
        if t not in cohorts.columns:raise ValueError('Missing formation cohort')
        x=cohorts.loc[ix[:i+1],t].to_numpy(float)
        y=target.iloc[1:i+1].to_numpy(float)
        if not np.isfinite(x).all():raise ValueError('Missing cohort observations')
        design=np.column_stack([np.ones(i),x[:-1]])
        if np.linalg.matrix_rank(design)!=2:raise ValueError('Unidentified slope')
        a,b=np.linalg.lstsq(design,y,rcond=None)[0]
        rows.append({'month':ix[i+1],'formation':str(t),'training_pairs':len(y),
                     'cohort':str(t),'forecast':a+b*x[-1],'mean':y.mean(),
                     'actual':target.iloc[i+1],'slope':b})
    return pd.DataFrame(rows).set_index('month')
