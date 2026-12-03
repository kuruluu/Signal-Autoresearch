"""Shared fixed-forecast loss inference; caller supplies registered settings.

Does not select a block length, perform model search or imply economic returns.
"""
import numpy as np
from .reality_check import stationary_indices


def summarize(actual,candidate,baselines,*,paths,blocks,seed,alpha,endpoints):
    y=np.asarray(actual,float);p=np.asarray(candidate,float);b=np.asarray(baselines,float)
    if y.ndim!=1 or p.shape!=y.shape or b.ndim!=2 or b.shape[0]!=len(y):raise ValueError('Forecast alignment mismatch')
    if not all(np.isfinite(v).all() for v in (y,p,b)):raise ValueError('Nonfinite forecasts')
    if len(y)<2 or endpoints<b.shape[1] or not 0<alpha<1 or paths<1 or not blocks or min(blocks)<1:raise ValueError('Explicit valid registered settings required')
    e=(p-y)**2;be=(b-y[:,None])**2;den=be.sum(0)
    if (den<=0).any():raise ValueError('Benchmark has zero forecast error')
    loss=be-e[:,None];bounds=[]
    for block in blocks:
        ix=stationary_indices(len(y),paths,1/block,np.random.default_rng(seed+block))
        draws=loss[ix].mean(1)
        bounds.append({'block':block,'interval':np.quantile(draws,[alpha/(2*endpoints),1-alpha/(2*endpoints)],axis=0).T.tolist()})
    return {'R2OS':(1-e.sum()/den).tolist(),'mean_loss_improvement':loss.mean(0).tolist(),
            'intervals':bounds,'interpretation':'Conditional fixed-forecast losses, not portfolio returns or upstream-refitted uncertainty; apply the preregistered primary/sensitivity distinction.'}
