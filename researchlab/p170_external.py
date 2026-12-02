"""Registered external earnings yield, selected column only."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p170_external_001'
DATA=ROOT/'research/replication_first/p63_archive/PredictorLSretWide.parquet'
def freeze():
    paths=[Path(__file__),DATA,OUT/'registration.json',ROOT/'researchlab/reality_check.py',ROOT/'research/replication_first/p170_audit/EP.do',ROOT/'research/replication_first/p02_audit/01_PortfolioFunction.R',ROOT/'research/replication_first/p122_audit/B_CompustatAnnual.do']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Selected Sign+1 NYSE EW quintiles monthly; annual ib/marketcap lag6months nonnegativeEP; sixmonth accounting availability plus nextmonth return; external not fixedDecember native','hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)
def run():
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    f=pd.read_parquet(DATA,columns=['date','EP']);f.index=pd.to_datetime(f.date).dt.to_period('M');result={}
    registration=json.loads((OUT/'registration.json').read_text())
    for start,end in registration['windows'].values():
        z=f.loc[start:end];assert z.index.equals(pd.period_range(start,end,freq='M')) and z.EP.notna().all()
    for name,start,end,seed in [('original_metadata','1957-01','1971-12',170000),('later','1978-01','2022-12',170100)]:
        z=f.loc[start:end];assert z.index.equals(pd.period_range(start,end,freq='M')) and z.EP.notna().all()
        x=z.EP.to_numpy()/100;ci=[]
        for block in [3,12,24]:
            ix=stationary_indices(len(x),10000,1/block,np.random.default_rng(seed+block))
            ci.append({'block_months':block,'annual_arithmetic_mean_ci95':np.quantile(x[ix].mean(1)*12,[.025,.975]).tolist()})
        result[name]={'months':len(x),'annual_arithmetic_gross_spread':float(x.mean()*12),'sharpe':float(x.mean()/x.std(ddof=1)*np.sqrt(12)),'bootstrap':ci,'gate':bool(x.mean()>0 and all(v['annual_arithmetic_mean_ci95'][0]>0 for v in ci))}
    final={'windows':result,'advance':all(v['gate'] for v in result.values()),'native_replication':False,'strategy_validated':False,'independent_confirmation':False}
    (OUT/'results.json').write_text(json.dumps(final,indent=2));print(json.dumps(final,indent=2))
if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
