import numpy as np
import pandas as pd


def design(y, factors):
    if not y.index.equals(factors.index) or not y.index.equals(pd.period_range(y.index[0],y.index[-1],freq='M')):
        raise ValueError('Exact contiguous monthly alignment required')
    if list(factors.columns)!=['Mkt-RF','SMB','HML']:raise ValueError('Registered FF3 only')
    yy=y.to_numpy(float);x=np.column_stack([np.ones(len(y)),factors.to_numpy(float)])
    if not np.isfinite(yy).all() or not np.isfinite(x).all():raise ValueError('Missing factor returns')
    if np.linalg.matrix_rank(x)!=4:raise ValueError('Unidentified factor model')
    return yy,x


def stats(y,x):
    return float(12*y.mean()),float(12*np.linalg.lstsq(x,y,rcond=None)[0][0])


def bootstrap_stats(y,x,indices):
    bx=x[indices];by=y[indices]
    xtx=np.einsum('bni,bnj->bij',bx,bx)
    xty=np.einsum('bni,bn->bi',bx,by)
    # A singular draw fails visibly rather than being selected out.
    beta=np.linalg.solve(xtx,xty[...,None])[...,0]
    return 12*by.mean(1),12*beta[:,0]
