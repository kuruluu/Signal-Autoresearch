import numpy as np
import pandas as pd

def forecast(cohorts,target,lag=6):
    ix=target.index
    if not isinstance(ix,pd.PeriodIndex) or ix.has_duplicates or not ix.equals(pd.period_range(ix.min(),ix.max(),freq='M')):raise ValueError('Invalid calendar')
    if not np.isfinite(target.to_numpy()).all():raise ValueError('Invalid target')
    rows=[]
    for i in range(240,len(ix)-1):
        t=ix[i];cohort=t-lag;feature_months=ix[:i+1]-lag
        if cohort not in cohorts.columns or not feature_months.isin(cohorts.index).all():raise ValueError('Missing cohort/features')
        x=cohorts.loc[feature_months,cohort].to_numpy(float);y=target.iloc[1:i+1].to_numpy(float)
        if not np.isfinite(x).all():raise ValueError('Invalid features')
        design=np.column_stack([np.ones(i),x[:-1]])
        if np.linalg.matrix_rank(design)!=2:raise ValueError('Unidentified slope')
        a,b=np.linalg.lstsq(design,y,rcond=None)[0]
        rows.append({'month':ix[i+1],'formation':str(t),'cohort':str(cohort),'feature_month':str(t-lag),'training_pairs':i,'forecast':a+b*x[-1],'mean':y.mean(),'actual':target.iloc[i+1],'slope':b})
    return pd.DataFrame(rows).set_index('month')
