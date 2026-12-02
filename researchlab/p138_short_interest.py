"""P138 input transformations; forecasting requires separate registration."""
import numpy as np

def standardized_linear_residual(values):
    x=np.asarray(values,float)
    if x.ndim!=1 or len(x)<3 or not np.isfinite(x).all():raise ValueError('Invalid short-interest history')
    t=np.arange(len(x),dtype=float);t-=t.mean()
    residual=x-x.mean()-t*np.dot(t,x-x.mean())/np.dot(t,t)
    sd=residual.std(ddof=1)
    if sd<=1e-12:raise ValueError('No residual variance')
    return residual/sd
