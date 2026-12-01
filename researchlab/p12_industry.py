"""Exploratory registered industry-index momentum, not executable holdings."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p12_industry_001'

def portfolio(returns,count=5):
    expected=pd.period_range(returns.index.min(),returns.index.max(),freq='M')
    if not returns.index.equals(expected) or not returns.columns.is_unique:raise ValueError('Invalid labels/calendar')
    if not np.isfinite(returns).all().all() or (returns<=-1).any().any() or (returns==-.9999).any().any() or 2*count>returns.shape[1]:raise ValueError('Invalid returns/count')
    cohorts={};rows=[];selections=[]
    for i in range(6,len(returns)):
        formation=(1+returns.iloc[i-6:i]).prod()-1
        ranked=sorted(returns.columns,key=lambda s:(float(formation[s]),s))
        short=ranked[:count];long=ranked[-count:]
        cohorts[i]=(long,short);selections.append({'formation_end':str(returns.index[i-1]),'first_holding':str(returns.index[i]),'long':long,'short':short})
        if i<11:continue
        active=[cohorts[j] for j in range(i-5,i+1)]
        today=returns.iloc[i]
        winner=float(np.mean([today[a].mean() for a,b in active]));loser=float(np.mean([today[b].mean() for a,b in active]))
        rows.append({'month':returns.index[i],'long':winner,'short':loser,'spread':winner-loser,'all':float(today.mean())})
    return pd.DataFrame(rows).set_index('month'),selections

def estimate(z):
    x=z.spread.to_numpy();excess=(z['long']-z['all']).to_numpy();ci=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(x),10000,1/block,np.random.default_rng(120100+block))
        ci.append({'block_months':block,'annual_arithmetic_spread_ci95':np.quantile(x[ix].mean(1)*12,[.025,.975]).tolist(),'long_minus_all_annual_mean_ci95':np.quantile(excess[ix].mean(1)*12,[.025,.975]).tolist()})
    return {'months':len(x),'annual_arithmetic_spread':float(x.mean()*12),'annualized_spread_sharpe':float(x.mean()/x.std(ddof=1)*np.sqrt(12)),'annual_arithmetic_long':float(z['long'].mean()*12),'annual_arithmetic_short':float(z['short'].mean()*12),'annual_arithmetic_all':float(z['all'].mean()*12),'bootstrap':ci,'effect_gate':bool(x.mean()>0 and all(v['annual_arithmetic_spread_ci95'][0]>0 for v in ci))}

def check():
    r=json.loads((OUT/'registration.json').read_text());assert hashlib.sha256((ROOT/r['input']).read_bytes()).hexdigest()==r['sha256'];return r

def freeze():
    check();paths=[Path(__file__),ROOT/'tests/test_p12_industry.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'Synthetic six-cohort and causality tests passed before outcomes'},f,indent=2)

def main():
    r=check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    f=pd.read_csv(ROOT/r['input'],index_col=0);f.columns=f.columns.str.strip();f.index=pd.to_datetime(f.index.astype(str),format='%Y%m').to_period('M')
    assert f.shape==(1110,30) and f.index.max()==pd.Period('2018-12')
    # Only required warmup/evaluation is inspected for numeric validity.
    f=f.loc['1963-07':'2018-12']/100;z,selections=portfolio(f)
    h=z.loc['1964-06':'1995-07'];later=z.loc['1999-09':'2018-12'];assert len(h)==374 and len(later)==232
    result={'historical_overlap':estimate(h),'later':estimate(later),'primary_source_values_certified':False,'native_replication':False,'strategy_validated':False}
    result['advance_effect']=bool(result['historical_overlap']['effect_gate'] and result['later']['effect_gate'])
    (OUT/'results.json').write_text(json.dumps(result,indent=2));z.to_csv(OUT/'monthly_returns.csv');(OUT/'selections.json').write_text(json.dumps(selections));print(json.dumps(result,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else main()
