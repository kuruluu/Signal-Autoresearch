import json,hashlib,subprocess,sys
from pathlib import Path
import numpy as np
import pandas as pd
from .p178_partial import spread
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p178_partial_001'

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve results')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p178_partial','-q'],cwd=ROOT,check=True)
    reg=json.loads((OUT/'registration.json').read_text());pairs=reg['pairs']
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    a=ROOT/'research/replication_first/p178_audit'
    rf=pd.read_csv(a/'rf_daily.csv',index_col='date',parse_dates=True).RF.loc['2007-01-25':'2022-12-30']
    assets={}
    for symbol in [x for pair in pairs for x in pair]:
        p=pd.read_csv(a/(symbol+'.csv'),index_col='date',parse_dates=True).adj_close.loc[rf.index.min():rf.index.max()]
        if not p.index.equals(rf.index):raise ValueError('Asset/RF session mismatch: '+symbol)
        assets[symbol]=p
    prices=pd.DataFrame(assets)
    paths=['researchlab/p178_partial.py','researchlab/p178_run.py','researchlab/reality_check.py','tests/test_p178_partial.py','research/replication_first/p178_partial_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Tests, input hashes and sessions checked before outcomes','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    s=spread(prices,rf,pairs);s.to_csv(OUT/'daily_spread.csv');results={}
    for name,start,end in [('historical','2007-01-26','2010-12-31'),('later','2013-01-02','2022-12-30')]:
        p=s.loc[start:end];v=p['aggregate'].to_numpy();bounds=[]
        for block in [21,63,126]:
            # Generate in bounded batches using a single seeded stream.
            rng=np.random.default_rng(178100+block);means=[]
            for j in range(20):
                idx=stationary_indices(len(v),500,1/block,rng);means.extend(252*v[idx].mean(1))
            bounds.append({'block_days':block,'annual_mean_ci95':np.quantile(means,[.025,.975]).tolist()})
        mean=float(252*v.mean())
        results[name]={'sessions':len(p),'annual_arithmetic_gross_excess_spread':mean,'bootstrap':bounds,'pair_annual_gross_means':(252*p.iloc[:,:6].mean()).to_dict(),'gate':bool(mean>0 and all(x['annual_mean_ci95'][0]>0 for x in bounds))}
    results.update(validated_strategy=False,leaderboard_admission=False,independent_confirmation=False,limits='Six recovered original pairs only; UWC missing. Close-to-close daily-reset gross spread, expenses embedded, no commissions/borrow/collateral/margin certification; not funded CAGR.')
    with (OUT/'results.json').open('x') as f:json.dump(results,f,indent=2,allow_nan=False)
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
