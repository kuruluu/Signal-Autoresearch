"""Frozen annual January conditional-effect partial replication."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p131_partial_001'

def annual(f):
    rows=[]
    for year,g in f.groupby(f.index.year):
        if g.index.month.nunique()!=12:raise ValueError('Incomplete calendar year')
        if not np.isfinite(g[['vwretd','rf']]).all().all():raise ValueError('Missing return')
        j=g.loc[g.index.month==1];rest=g.loc[g.index.month>1]
        jan=float((1+j.vwretd).prod()-(1+j.rf).prod())
        target=float((1+rest.vwretd).prod()-(1+rest.rf).prod())
        rows.append({'year':year,'jan_excess':jan,'target':target})
    return pd.DataFrame(rows)

def estimate(f):
    y=f.target.to_numpy();pos=f.jan_excess.to_numpy()>0;neg=f.jan_excess.to_numpy()<0
    point=float(y[pos].mean()-y[neg].mean());cis=[]
    for b in [1,3,5]:
        idx=stationary_indices(len(y),10000,1/b,np.random.default_rng(131000+b));pp=pos[idx];nn=neg[idx];yy=y[idx]
        valid=(pp.sum(1)>0)&(nn.sum(1)>0)
        v=(np.where(pp,yy,0).sum(1)[valid]/pp.sum(1)[valid]-np.where(nn,yy,0).sum(1)[valid]/nn.sum(1)[valid])
        cis.append({'block_years':b,'valid_draws':int(valid.sum()),'spread_ci95':np.quantile(v,[.025,.975]).tolist()})
    return {'years':len(y),'positive_n':int(pos.sum()),'negative_n':int(neg.sum()),'ties':int((~(pos|neg)).sum()),'positive_mean':float(y[pos].mean()),'negative_mean':float(y[neg].mean()),'spread':point,'bootstrap':cis,'effect_gate':bool(point>0 and all(z['valid_draws']>=9500 and z['spread_ci95'][0]>0 for z in cis))}

def freeze():
    paths=[Path(__file__),ROOT/'tests/test_p131_january.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'Synthetic annualholdingreturn andmissinginput checks passed before outcomes'},f,indent=2)

def main():
    r=json.loads((OUT/'registration.json').read_text());assert hashlib.sha256((ROOT/r['input']).read_bytes()).hexdigest()==r['sha256']
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    f=pd.read_csv(ROOT/r['input'],parse_dates=['date']).set_index('date');assert f.index.is_unique and f.index.max()<pd.Timestamp('2024-01-01')
    results={}
    for name,(start,end) in [('historical',r['historical_years']),('later',r['later_years'])]:
        a=annual(f.loc[str(start):str(end)]);assert len(a)==end-start+1;a.to_csv(OUT/(name+'_annual.csv'),index=False);results[name]=estimate(a)
    h=results['historical'];t=r['original_targets'];results['numerical_match']=bool(all(h[k]==t[k] for k in ['positive_n','negative_n']) and all(abs(h[k]-t[k])<=.005 for k in ['positive_mean','negative_mean','spread']))
    results['advance']=bool(results['numerical_match'] and h['effect_gate'] and results['later']['effect_gate']);results['strategy_validated']=False
    (OUT/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else main()
