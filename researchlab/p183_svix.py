import numpy as np
import pandas as pd

def forecast(cohorts,market,rf):
    ix=market.index
    if not isinstance(ix,pd.PeriodIndex) or ix.has_duplicates or not ix.equals(pd.period_range(ix.min(),ix.max(),freq='M')) or not ix.equals(rf.index):raise ValueError('Invalid calendar')
    if not np.isfinite(market.to_numpy()).all() or not np.isfinite(rf.to_numpy()).all() or (rf<=-1).any():raise ValueError('Invalid returns')
    rows=[]
    for i in range(len(ix)-1):
        t=ix[i]
        if t<pd.Period('1996-01',freq='M'):continue
        if t not in cohorts.columns or t not in cohorts.index:raise ValueError('Missing cohort')
        variance=float(cohorts.loc[t,t])
        if not np.isfinite(variance) or variance<0:raise ValueError('Invalid variance')
        rows.append({'month':ix[i+1],'formation':str(t),'forecast':(1+rf.iloc[i])*variance/12,
                     'mean':market.iloc[:i+1].mean(),'actual':market.iloc[i+1]})
    return pd.DataFrame(rows).set_index('month')
