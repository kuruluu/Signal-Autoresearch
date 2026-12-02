import numpy as np
import pandas as pd
from .p199_posterior import posterior


def prepare(f):
    dates=pd.PeriodIndex(f.Date.astype(int).astype(str),freq='M')
    f=f.copy();f.index=dates
    if dates.has_duplicates or not dates.equals(pd.period_range(dates[0],dates[-1],freq='M')):raise ValueError('Calendar mismatch')
    x=np.log(f['12-month moving sum of dividends']/f['S&P 500 index']).shift(1)
    y=f['CRSP value-weighted S&P 500 return']-f['Risk-free rate']
    a=pd.DataFrame({'y':y,'x':x}).loc['1927-01':'2010-12']
    if len(a)!=1008 or not np.isfinite(a).all().all():raise ValueError('Invalid predictor/target')
    return a


def forecast_one(frame,i,integrator=posterior):
    if i<240:raise ValueError('Insufficient warmup')
    prior=frame.iloc[:i];t=frame.index[i];current=float(frame.x.iloc[i])
    means,ess,mcse=integrator(prior.y.to_numpy(),prior.x.to_numpy(),current,t.year*100+t.month)
    return {'month':str(t),'actual':float(frame.y.iloc[i]),'unconstrained':float(means[0]),'EP':float(means[1]),'mean':float(prior.y.mean()),'ESS':np.asarray(ess).tolist(),'MCSE':np.asarray(mcse).tolist()}
