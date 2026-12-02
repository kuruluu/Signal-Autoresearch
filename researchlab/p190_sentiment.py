"""Use a newly fitted supervised-index cohort at each formation month."""
import numpy as np
import pandas as pd


def forecast(cohorts, target):
    idx=target.index
    if not idx.equals(pd.period_range(idx[0],idx[-1],freq='M')) or not np.isfinite(target).all():
        raise ValueError('Invalid target calendar/values')
    rows=[]
    for i in range(144,len(idx)-1):
        t=idx[i]
        if t not in cohorts.columns:raise ValueError('Missing dated PLS cohort')
        x=cohorts.loc[idx[:i+1],t].to_numpy(float)
        y=target.iloc[1:i+1].to_numpy(float)
        if not np.isfinite(x).all():raise ValueError('Missing PLS cohort feature; never fill final column')
        design=np.column_stack([np.ones(i),x[:-1]])
        if np.linalg.matrix_rank(design)!=2:raise ValueError('Unidentified slope')
        a,b=np.linalg.lstsq(design,y,rcond=None)[0]
        rows.append((idx[i+1],str(t),str(t),i,a+b*x[-1],y.mean(),target.iloc[i+1]))
    return pd.DataFrame(rows,columns=['month','formation','cohort','training_n','forecast','mean','actual']).set_index('month')
