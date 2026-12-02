"""Native fixed-calibration capped volatility allocation, optimistic gross screen."""
from pathlib import Path
import hashlib,io,json,sys,zipfile
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p144_native_001'
PACKAGE=ROOT/'research/replication_first/p144_audit/native_package.zip'

def allocation(excess,rf,variance,initial=120):
    r,f,v=map(lambda x:np.asarray(x,float),(excess,rf,variance))
    if r.shape!=f.shape or r.shape!=v.shape or r.ndim!=1 or len(r)<=initial or not all(np.isfinite(a).all() for a in [r,f,v]) or (v<=0).any():raise ValueError('Invalid inputs')
    c=r[:initial].std(ddof=1)/(r[:initial]/v[:initial]).std(ddof=1)
    if not np.isfinite(c) or c<=0:raise ValueError('Invalid calibration')
    w=np.minimum(c/v[initial:],2)
    return c,w,w*r[initial:]+f[initial:]

def stats(total,excess):
    total=np.asarray(total,float)
    if (total<=-1).any():raise ValueError('Insolvent path')
    wealth=np.r_[1.,np.cumprod(1+total)]
    native=wealth[1:]
    return {'gross_cagr':float(np.expm1(np.log1p(total).mean()*12)),
            'month_end_max_drawdown':float(np.max(1-wealth/np.maximum.accumulate(wealth))),
            'native_dd_without_initial_wealth':float(np.max(1-native/np.maximum.accumulate(native))),
            'excess_sharpe':float(np.mean(excess)/np.std(excess,ddof=1)*np.sqrt(12)),
            'terminal_gross_wealth_10000':float(10000*wealth[-1])}

def check():
    reg=json.loads((OUT/'registration.json').read_text());assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest()==reg['package_sha256']

def freeze():
    check();paths=[Path(__file__),ROOT/'tests/test_p144_native.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Synthetic causality/calibration/cap/RF/DD checks passed before outcomes','hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)

def run():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    with zipfile.ZipFile(PACKAGE) as z:
        market=pd.read_stata(io.BytesIO(z.read('FFMonth_1926Jul_2017.dta')))
        var=pd.read_stata(io.BytesIO(z.read('FactorVar.dta')))
    market['month']=pd.PeriodIndex(market.dateff,freq='M')
    var['target_month']=pd.PeriodIndex(pd.to_datetime(dict(year=var.year.astype(int),month=var.month.astype(int),day=1)),freq='M')+1
    paired=market.merge(var[['target_month','var_mkt']],left_on='month',right_on='target_month',validate='one_to_one').sort_values('month')
    assert pd.PeriodIndex(paired.month).equals(pd.period_range('1926-08','2017-12',freq='M'))
    r=paired.mktrf.to_numpy(float);f=paired.rf.to_numpy(float);v=paired.var_mkt.to_numpy(float)
    c,w,total=allocation(r,f,v)
    # Independent calendar lookup and explicit sample variance calculation.
    lookup={pd.Period(year=int(row.year),month=int(row.month),freq='M'):float(row.var_mkt) for row in var.itertuples()}
    rows=[]
    for row in market.sort_values('month').itertuples():
        prev=row.month-1
        if prev in lookup:rows.append((row.month,float(row.mktrf),float(row.rf),lookup[prev]))
    a=[row[1] for row in rows[:120]];b=[row[1]/row[3] for row in rows[:120]]
    ca=(sum((x-sum(a)/120)**2 for x in a)/sum((x-sum(b)/120)**2 for x in b))**.5
    ww=np.array([min(ca/row[3],2) for row in rows[120:]])
    tt=np.array([weight*row[1]+row[2] for weight,row in zip(ww,rows[120:])])
    difference=max(float(np.max(abs(ww-w))),float(np.max(abs(tt-total))))
    assert difference<=1e-10 and len(total)==977
    base=r[120:]+f[120:]
    loss=np.log1p(total)-np.log1p(base)
    intervals=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(loss),10000,1/block,np.random.default_rng(144000+block))
        intervals.append({'block_months':block,'monthly_loggrowth_advantage_ci95':np.quantile(loss[ix].mean(1),[.025,.975]).tolist()})
    beta=np.linalg.lstsq(np.column_stack([np.ones(len(w)),r[120:]]),w*r[120:],rcond=None)[0]
    result={'months':977,'calibration_C':c,'independent_max_abs_difference':difference,'strategy':stats(total,w*r[120:]),'market':stats(base,r[120:]),'monthly_gross_alpha':float(beta[0]),'market_beta':float(beta[1]),'monthly_mean_loggrowth_advantage':float(loss.mean()),'bootstrap':intervals,'advance':bool(loss.mean()>0 and all(x['monthly_loggrowth_advantage_ci95'][0]>0 for x in intervals)),'strategy_validated':False,'independent_confirmation':False,'costs_and_borrowing_spread_included':False}
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    pd.DataFrame({'month':paired.month.iloc[120:].astype(str),'weight':w,'strategy_total':total,'market_total':base}).to_csv(OUT/'gross_panel.csv',index=False)
if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
