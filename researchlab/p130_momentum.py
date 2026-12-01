"""Registered P130 adjusted-unit mechanism diagnostic, never orders."""
from pathlib import Path
import json, hashlib, sys
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p130_etf_001'

def targets(close):
    month=close.groupby(close.index.to_period('M')).last()
    momentum=month/month.shift(12)-1
    result={}
    for period,row in momentum.dropna().iterrows():
        winner='SPY' if row.SPY>=row.EFA else 'EFA'
        result[period+1]=winner if row[winner]>row.BIL else 'BIL'
    return result

def path(op,cl,schedule,mode='strategy',capital=10000):
    """Mark old units at open before reallocating; no same-close signals."""
    if not op.index.equals(cl.index) or list(op)!=list(cl):raise ValueError('Misaligned prices')
    if not np.isfinite(op).all().all() or not np.isfinite(cl).all().all() or (op<=0).any().any() or (cl<=0).any().any():raise ValueError('Invalid prices')
    units=np.zeros(len(cl.columns)); values=[];fills=[];last=None;wealth=capital
    for date in cl.index:
        period=date.to_period('M')
        opening=op.loc[date].to_numpy()
        if values:wealth=float(units@opening)
        if last!=period:
            w=np.zeros(len(units))
            if mode=='benchmark':w[cl.columns.get_loc('SPY')]=.5;w[cl.columns.get_loc('EFA')]=.5
            else:w[cl.columns.get_loc(schedule[period] if mode=='strategy' else mode)]=1
            desired=wealth*w/opening
            if not np.allclose(desired,units,rtol=1e-12,atol=1e-12):
                fills.append({'date':str(date.date()),'opening_wealth':wealth,'units':desired.tolist()})
            units=desired;last=period
        wealth=float(units@cl.loc[date].to_numpy());values.append(wealth)
    return pd.Series(values,index=cl.index),fills

def hashes(paths):return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

def registration():
    r=json.loads((OUT/'registration.json').read_text())
    for p,h in r['hashes'].items():
        if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h:raise ValueError('Input changed')
    return r

def freeze():
    registration()
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':hashes([Path(__file__),ROOT/'tests/test_p130_momentum.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']),'stage':'Synthetic accounting and timing tests passed before outcomes'},f,indent=2)

def main():
    r=registration(); frozen=json.loads((OUT/'analysis_freeze.json').read_text())
    for p,h in frozen['hashes'].items():
        if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h:raise ValueError('Implementation changed')
    raw=json.loads((ROOT/r['input']).read_text());frames={}
    for s in r['symbols']:
        f=pd.DataFrame(raw[s]);f.index=pd.to_datetime(f.t,utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None).dt.normalize();frames[s]=f
    ix=frames['SPY'].index
    assert all(f.index.equals(ix) for f in frames.values()) and ix.is_unique and ix.is_monotonic_increasing and ix.max()<pd.Timestamp('2024-01-01')
    op=pd.DataFrame({s:f.o for s,f in frames.items()});cl=pd.DataFrame({s:f.c for s,f in frames.items()});schedule=targets(cl)
    op=op.loc['2017-02-01':];cl=cl.loc[op.index];series={};summary={}
    for mode in ['strategy','benchmark','SPY','BIL']:
        v,fills=path(op,cl,schedule,mode);series[mode]=v
        levels=np.r_[10000,v.to_numpy()];dd=levels/np.maximum.accumulate(levels)-1
        summary[mode]={'terminal_wealth':float(v.iloc[-1]),'gross_cagr':float((v.iloc[-1]/10000)**(12/83)-1),'close_marked_max_drawdown':float(dd.min()),'allocation_events':len(fills)}
    daily=pd.DataFrame(series);monthly=daily.groupby(daily.index.to_period('M')).last();logs=np.log(monthly/monthly.shift(1));logs.iloc[0]=np.log(monthly.iloc[0]/10000)
    assert len(logs)==83 and np.isfinite(logs).all().all()
    contrasts=np.column_stack([logs.strategy-logs.BIL,logs.strategy-logs.benchmark]);cis=[]
    for block in [3,12,24]:
        idx=stationary_indices(len(logs),10000,1/block,np.random.default_rng(130000+block))
        cis.append({'block_months':block,'paths':10000,'annual_log_advantage_ci95':np.quantile(contrasts[idx].mean(1)*12,[.025,.975],axis=0).tolist()})
    result={'months':83,'summary':summary,'annual_log_advantages_cash_then_benchmark':(contrasts.mean(0)*12).tolist(),'bootstrap':cis,'advance':bool((contrasts.mean(0)>0).all() and all(np.array(x['annual_log_advantage_ci95'])[0].min()>0 for x in cis)),'strategy_validated':False,'independent_confirmation':False,'execution_costs_measured':False}
    monthly.to_csv(OUT/'monthly_wealth.csv');daily.to_csv(OUT/'daily_wealth.csv')
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else main()
