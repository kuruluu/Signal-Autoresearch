import numpy as np
import pandas as pd


def forecast(cohorts,monthly,horizon,first):
    idx=monthly.index
    if not idx.equals(pd.period_range(idx[0],idx[-1],freq='M')) or not np.isfinite(monthly).all():raise ValueError('Invalid target')
    labels=pd.concat([monthly.shift(-j) for j in range(1,horizon+1)],axis=1).sum(axis=1,min_count=horizon)
    rows=[]
    for i,t in enumerate(idx):
        if t<pd.Period(first,freq='M') or i+horizon>=len(idx):continue
        n=i-horizon+1
        if n<120:raise ValueError('Insufficient matured pairs')
        xx=cohorts.loc[idx[:n],t].to_numpy(float);current=float(cohorts.loc[t,t]);yy=labels.iloc[:n].to_numpy(float)
        if not np.isfinite(xx).all() or not np.isfinite(current) or not np.isfinite(yy).all():raise ValueError('Missing inputs')
        design=np.column_stack([np.ones(n),xx])
        if np.linalg.matrix_rank(design)!=2:raise ValueError('Unidentified predictor')
        a,b=np.linalg.lstsq(design,yy,rcond=None)[0]
        rows.append((t,labels.iloc[i],a+b*current,yy.mean(),n,str(idx[n-1]+horizon)))
    return pd.DataFrame(rows,columns=['formation','actual','forecast','mean','training_n','last_training_end']).set_index('formation')
