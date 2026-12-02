"""Registered revised-data constructed-return SOP forecast."""
import numpy as np
import pandas as pd

def forecasts(panel):
    if not isinstance(panel.index,pd.PeriodIndex) or panel.index.freqstr!='M' or panel.index.has_duplicates:
        raise ValueError('Monthly unique index required')
    if not panel.index.equals(pd.period_range(panel.index.min(),panel.index.max(),freq='M')):
        raise ValueError('Missing or unordered months')
    if not np.isfinite(panel[['P','D','E']].to_numpy()).all() or (panel[['P','E']]<=0).any().any() or (panel.D<0).any():
        raise ValueError('Invalid levels')
    actual=np.log((panel.P+panel.D/12)/panel.P.shift(1))
    rows=[]
    for t in range(240,len(panel)-1):
        month=panel.index[t+1]
        history=actual.loc['1928-01':panel.index[t]]
        if len(history)<240:continue
        growth=(np.log(panel.E.iloc[t])-np.log(panel.E.iloc[t-240]))/240
        dividend=np.log1p(panel.D.iloc[t]/(12*panel.P.iloc[t]))
        rows.append({'month':month,'formation':str(panel.index[t]),'SOP':growth+dividend,
                     'mean':history.mean(),'actual':actual.iloc[t+1],
                     'growth':growth,'dividend':dividend})
    return pd.DataFrame(rows).set_index('month')
