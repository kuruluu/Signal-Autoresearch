"""Prior-only ETF risk-parity mechanism and synthetic adjusted-unit ledger.

No broker calls. Financing/fees are registered scenarios, not actual quotes.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p174_causal_001'


def targets(close):
    if not close.index.is_unique or not close.index.is_monotonic_increasing:
        raise ValueError('Invalid chronology')
    monthly=close.groupby(close.index.to_period('M')).last()
    if not monthly.index.equals(pd.period_range(monthly.index.min(),monthly.index.max(),freq='M')):
        raise ValueError('Missing calendar month')
    returns=monthly.pct_change(fill_method=None)
    schedule={};benchmark=np.array([.6,.4])
    for i in range(36,len(monthly)):
        prior=returns.iloc[i-35:i+1].to_numpy()
        if prior.shape!=(36,2) or not np.isfinite(prior).all():
            raise ValueError('Incomplete 36-month history')
        cov=np.cov(prior,rowvar=False,ddof=1)*12
        sd=np.sqrt(np.diag(cov))
        if not np.isfinite(sd).all() or (sd<=0).any():
            raise ValueError('Degenerate volatility')
        weights=1/sd;weights/=weights.sum()
        variance=float(weights@cov@weights)
        if variance<=0:raise ValueError('Degenerate portfolio variance')
        leverage=min(2.,float(np.sqrt((benchmark@cov@benchmark)/variance)))
        schedule[monthly.index[i]+1]=weights*leverage
    return schedule


def rebalance(cash,units,price,weights,bps=5.,commission=1.):
    """Solve target dollar weights against wealth remaining after fees."""
    units=np.asarray(units,float);price=np.asarray(price,float);weights=np.asarray(weights,float)
    if not (units.shape==price.shape==weights.shape) or (weights<0).any() or weights.sum()>2+1e-12:
        raise ValueError('Invalid target')
    before=float(cash+units@price)
    if before<=0:raise ValueError('Nonpositive equity')
    old=units*price
    def charges(equity):
        delta=equity*weights-old
        return float(np.abs(delta).sum()*bps/10000+commission*np.count_nonzero(np.abs(delta)>1e-8))
    if np.allclose(before*weights,old,rtol=0,atol=1e-8):
        return float(cash),units.copy(),0.,0.,0
    if before<=charges(0):raise ValueError('Insufficient equity for fees')
    lo=0.;hi=before
    for _ in range(80):
        mid=(lo+hi)/2
        if mid+charges(mid)>before:hi=mid
        else:lo=mid
    after=(lo+hi)/2;new=after*weights/price;delta=(new-units)*price
    fee=charges(after);newcash=float(cash-delta.sum()-fee)
    if abs(newcash)<1e-9:newcash=0.
    assert abs(newcash+new@price+fee-before)<1e-6
    return newcash,new,fee,float(np.abs(delta).sum()),int(np.count_nonzero(np.abs(delta)>1e-8))


def simulate(op,cl,schedule,apr=.08,capital=10000.,bps=5.,commission=1.,liquidate=True):
    if not op.index.equals(cl.index) or list(op.columns)!=list(cl.columns):
        raise ValueError('Misaligned bars')
    if not op.index.is_unique or not op.index.is_monotonic_increasing:
        raise ValueError('Invalid chronology')
    if not len(op) or not np.isfinite(op).all().all() or not np.isfinite(cl).all().all() or (op<=0).any().any() or (cl<=0).any().any():
        raise ValueError('Invalid bars')
    cash=float(capital);units=np.zeros(len(op.columns));previous=None;lastperiod=None;rows=[];fills=[];breaches=[]
    for i,d in enumerate(op.index):
        price=op.iloc[i].to_numpy();closing=cl.iloc[i].to_numpy();period=d.to_period('M')
        interest=0.;fee=0.;turnover=0.;tickets=0
        if previous is not None and cash<0:
            days=(d-previous).days
            interest=-cash*((1+apr/365)**days-1);cash-=interest
        opening=float(cash+units@price);openinggross=float(units@price)
        if opening<=0:
            breaches.append({'date':str(d.date()),'stage':'open','reason':'nonpositive_equity'})
            rows.append(dict(date=d,equity=opening,cash=cash,gross=openinggross,leverage=float('inf'),fees=0.,financing=interest,turnover=0.,tickets=0))
            break
        if opening<.3*openinggross:
            breaches.append({'date':str(d.date()),'stage':'open','reason':'maintenance'})
        if period!=lastperiod:
            if period not in schedule:raise ValueError('Missing precomputed target')
            before=units.copy()
            cash,units,fee,turnover,tickets=rebalance(cash,units,price,schedule[period],bps,commission)
            fills.append(dict(date=str(d.date()),stage='open',units=(units-before).tolist(),prices=price.tolist(),fees=fee))
            lastperiod=period
        equity=float(cash+units@closing);gross=float(units@closing)
        if equity<=0 or equity<.3*gross:
            breaches.append({'date':str(d.date()),'stage':'close','reason':'nonpositive_equity' if equity<=0 else 'maintenance'})
        gross_before_liquidation=gross
        leverage_before_liquidation=gross/equity if equity>0 else float('inf')
        if i==len(op)-1 and liquidate and equity>0:
            terminal=float(np.abs(units*closing).sum()*bps/10000+commission*np.count_nonzero(np.abs(units)>1e-8))
            turnover+=float(np.abs(units*closing).sum());tickets+=int(np.count_nonzero(np.abs(units)>1e-8));fee+=terminal
            fills.append(dict(date=str(d.date()),stage='terminal_close',units=(-units).tolist(),prices=closing.tolist(),fees=terminal))
            cash+=float(units@closing)-terminal;units[:]=0.;equity=cash;gross=0.
        rows.append(dict(date=d,equity=equity,cash=cash,gross=gross,leverage=gross/equity if equity>0 else float('inf'),gross_before_liquidation=gross_before_liquidation,leverage_before_liquidation=leverage_before_liquidation,fees=fee,financing=interest,turnover=turnover,tickets=tickets))
        previous=d
        if equity<=0:break
    return pd.DataFrame(rows).set_index('date'),fills,breaches


def load_inputs():
    frames={}
    for symbol in ['SPY','IEF']:
        f=pd.read_csv(ROOT/f'research/data/{symbol}.csv');f.index=pd.to_datetime(f.date)
        if not f.index.is_unique or not f.index.is_monotonic_increasing or f.index.max()>pd.Timestamp('2023-12-31'):
            raise ValueError('Invalid or sealed input dates')
        if not np.isfinite(f[['adj_open','adj_close']]).all().all() or (f[['adj_open','adj_close']]<=0).any().any():
            raise ValueError('Invalid adjusted bars')
        frames[symbol]=f
    if not frames['SPY'].index.equals(frames['IEF'].index):raise ValueError('Missing paired sessions')
    op=pd.DataFrame({s:f.adj_open for s,f in frames.items()})
    cl=pd.DataFrame({s:f.adj_close for s,f in frames.items()})
    return op,cl
