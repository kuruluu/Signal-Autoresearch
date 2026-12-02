"""Registered daily-reset ETF spread, not a funded account ledger."""
import numpy as np
import pandas as pd

def spread(prices,rf,pairs):
    if prices.index.has_duplicates or not prices.index.is_monotonic_increasing or not prices.index.equals(rf.index):
        raise ValueError('Mismatched sessions')
    if not np.isfinite(prices.to_numpy()).all() or (prices<=0).any().any() or not np.isfinite(rf.to_numpy()).all():
        raise ValueError('Invalid input')
    if len(pairs)!=6 or len({s for pair in pairs for s in pair})!=12:raise ValueError('Expected six distinct pairs')
    returns=prices.pct_change(fill_method=None).iloc[1:]
    rates=rf.iloc[1:]
    out=pd.DataFrame({a+'/'+b:(returns[a]-rates)-.5*(returns[b]-rates) for a,b in pairs})
    out['aggregate']=out.mean(axis=1)
    return out
