"""Frozen fractional ETF pairs diagnostic; no broker/account execution."""
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
R=Path(__file__).resolve().parents[1];O=R/'research/replication_first/p129_etf_001'

def choose_pairs(close, volume, count=5):
    eligible=[s for s in sorted(close) if np.isfinite(close[s]).all() and (close[s]>0).all() and np.isfinite(volume[s]).all() and (volume[s]>0).all()]
    norm=close[eligible]/close[eligible].iloc[0]
    distances={(a,b):float(np.square(norm[a]-norm[b]).sum()) for i,a in enumerate(eligible) for b in eligible[i+1:]}
    nearest=set()
    for s in eligible:
        candidates=[p for p in distances if s in p]
        if candidates:nearest.add(min(candidates,key=lambda p:(distances[p],p)))
    selected=sorted(nearest,key=lambda p:(distances[p],p))[:count]
    return [{'pair':p,'distance':distances[p],'sigma':float((norm[p[0]]-norm[p[1]]).std(ddof=1))} for p in selected]

def pair_path(opens,closes,normalized,sigma,previous_close,previous_spread,leg=10000/60):
    """Arrays begin on first trading session; signals known at prior close."""
    op,cl,norm=np.asarray(opens,float),np.asarray(closes,float),np.asarray(normalized,float)
    if op.shape!=cl.shape or norm.shape!=cl.shape or cl.ndim!=2 or cl.shape[1]!=2 or len(cl)<1:raise ValueError('Invalid pair panel')
    if not np.isfinite(op).all() or not np.isfinite(cl).all() or not np.isfinite(norm).all() or (op<=0).any() or (cl<=0).any():raise ValueError('Invalid prices')
    n=len(cl);pnl=np.zeros(n);gross=np.zeros(n);q=np.zeros(2);prev=np.asarray(previous_close,float);entry_sign=0;fills=[]
    if not np.isfinite(sigma) or sigma<=0:return pnl,gross,fills
    pending=('entry',int(np.sign(previous_spread))) if abs(previous_spread)>2*sigma else None
    for i in range(n):
        # Carry overnight exposure until the actual next-open fill.
        pnl[i]+=float(q@(op[i]-prev))
        if pending:
            action,sign=pending
            if action=='exit':
                fills.append({'day':i,'action':'exit_open','units':q.tolist(),'price':op[i].tolist()});q=np.zeros(2);entry_sign=0
            elif i<n-1:  # no entry on predetermined terminal day
                q=np.array([-sign*leg/op[i,0],sign*leg/op[i,1]]);entry_sign=sign
                fills.append({'day':i,'action':'entry_open','units':q.tolist(),'price':op[i].tolist()})
            pending=None
        pnl[i]+=float(q@(cl[i]-op[i]));gross[i]=float(abs(q*cl[i]).sum())
        spread=norm[i,0]-norm[i,1]
        if i==n-1:
            if np.any(q):fills.append({'day':i,'action':'exit_terminal_close','units':q.tolist(),'price':cl[i].tolist()})
            q=np.zeros(2)
        elif np.any(q):
            if spread*entry_sign<=0:pending=('exit',0)
        elif abs(spread)>2*sigma:pending=('entry',int(np.sign(spread)))
        prev=cl[i]
    return pnl,gross,fills

def check_registration():
    s=json.loads((O/'registration.json').read_text())
    for p,h in s['hashes'].items():
        if hashlib.sha256((R/p).read_bytes()).hexdigest()!=h:raise ValueError('Changed scientific input')
    return s

def freeze():
    check_registration()
    paths=[Path(__file__),R/'researchlab/reality_check.py',R/'tests/test_p129_pairs.py',O/'registration.json']
    with (O/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'Synthetic accounting checks passed before market outcome evaluation'},f,indent=2)

def main():
    s=check_registration();frozen=json.loads((O/'analysis_freeze.json').read_text())
    for p,h in frozen['hashes'].items():
        if hashlib.sha256((R/p).read_bytes()).hexdigest()!=h:raise ValueError('Changed implementation')
    frames={symbol:pd.read_csv(R/'research/data'/f'{symbol}.csv',parse_dates=['date']).set_index('date').sort_index() for symbol in s['universe']}
    index=next(iter(frames.values())).index
    for f in frames.values():
        if not index.equals(f.index) or not f.index.is_unique or f.index.max().year!=2023:raise ValueError('Unaligned/bounded source')
        if not np.isfinite(f[['adj_open','adj_close','volume']]).all().all() or (f[['adj_open','adj_close']]<=0).any().any():raise ValueError('Invalid input')
    close=pd.DataFrame({k:f.adj_close for k,f in frames.items()});opens=pd.DataFrame({k:f.adj_open for k,f in frames.items()});volume=pd.DataFrame({k:f.volume for k,f in frames.items()})
    total=pd.Series(0.,index=index);gross=total.copy();selections=[];trades=[]
    for start in pd.period_range('2016-08','2023-12',freq='M'):
        formation=(index.to_period('M')>=start-12)&(index.to_period('M')<start)
        trading=(index.to_period('M')>=start)&(index.to_period('M')<=min(start+5,pd.Period('2023-12')))
        fc=close.loc[formation];tc=close.loc[trading];op=opens.loc[trading]
        assert fc.index.to_period('M').unique().equals(pd.period_range(start-12,start-1,freq='M'))
        pairs=choose_pairs(fc,volume.loc[formation]);selections.append({'cohort':str(start),'pairs':pairs})
        for info in pairs:
            pair=list(info['pair']);base=fc[pair].iloc[0];normal=tc[pair]/base;prior=fc[pair].iloc[-1];spread=float((prior/base).iloc[0]-(prior/base).iloc[1])
            pp,gg,ff=pair_path(op[pair],tc[pair],normal,info['sigma'],prior,spread)
            total.loc[trading]+=pp;gross.loc[trading]+=gg
            trades.extend({'cohort':str(start),'pair':pair,**v,'date':str(tc.index[v['day']].date())} for v in ff)
    evaluated=total.loc['2017-01':'2023-12']/10000
    months=evaluated.groupby(evaluated.index.to_period('M')).sum();assert months.index.equals(pd.period_range('2017-01','2023-12',freq='M'))
    x=months.to_numpy();ci=[]
    for block in (3,12,24):
        idx=stationary_indices(len(x),10000,1/block,np.random.default_rng(129000+block))
        ci.append({'block':block,'paths':10000,'seed':129000+block,'annual_arithmetic_pnl_base_ci95':np.quantile(x[idx].mean(1)*12,[.025,.975]).tolist()})
    result={'months':len(x),'annual_arithmetic_pnl_base':float(x.mean()*12),'evaluation_total_pnl_usd':float(evaluated.sum()*10000),'max_gross_synthetic_notional_usd':float(gross.loc['2017':].max()),'cohorts':len(selections),'empty_slots':sum(5-len(z['pairs']) for z in selections),'fills':len(trades),'bootstrap':ci,'advance':bool(x.mean()>0 and all(z['annual_arithmetic_pnl_base_ci95'][0]>0 for z in ci)),'strategy_validated':False,'capital_account_simulated':False,'independent_confirmation':False}
    # Local derived series stay out of public checkpoints.
    evaluated.to_csv(O/'daily_pnl_base.csv');(O/'trades.json').write_text(json.dumps(trades));(O/'selections.json').write_text(json.dumps(selections))
    with (O/'results.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    import sys
    freeze() if '--freeze' in sys.argv else main()
