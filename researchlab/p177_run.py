"""Registered P177 descriptive and causal aggregate-factor analysis."""
import json,hashlib,subprocess,sys
from pathlib import Path
import numpy as np
import pandas as pd
from .p176_run import factor
from .p177_mechanism import prepare,fit,evaluate
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p177_mechanism_001'

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve results')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p177_mechanism','-q'],cwd=ROOT,check=True)
    reg=json.loads((OUT/'registration.json').read_text());source=ROOT/reg['input']['path']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==reg['input']['sha256']
    data={f:factor(source,s,25) for f,s in [('SMB','SMB'),('MKT','MKT'),('HMLFF','HML FF'),('UMD','UMD'),('QMJ','QMJ Factors')]}
    panel=pd.DataFrame(data).loc['1957-06':'2022-01']
    # QMJ begins July; June QMJ is not needed, so do not fabricate it.
    assert panel.iloc[1:].notna().all().all()
    lag=panel.MKT.shift(1)
    p=prepare(panel.iloc[1:]);p['lagMKT']=lag.iloc[1:]
    assert p.index.equals(pd.period_range('1957-07','2022-01',freq='M'))
    paths=['researchlab/p177_mechanism.py','researchlab/p177_run.py','researchlab/p176_run.py','researchlab/reality_check.py','tests/test_p177_mechanism.py','research/replication_first/p177_mechanism_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Synthetic tests and source/calendar checks passed before outcomes','hashes':{x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in paths}},f,indent=2)
    native=p.loc['1957-07':'2012-12'];base=fit(native,False);aug=fit(native,True)
    result={'descriptive':{'months':len(native),'annual_base_alpha':float(base[0]*12),'annual_augmented_alpha':float(aug[0]*12),'annual_alpha_increase':float((aug[0]-base[0])*12),'quality_loading':float(aug[-1]),'scope':'Revised-data descriptive OLS, not traded intercept or exact native replication'}}
    scored=evaluate(p);assert str(scored.index[0])=='1962-07';scored.to_csv(OUT/'scored_panel.csv')
    for name,start,end in [('historical','1962-07','2012-12'),('later','2019-01','2022-01')]:
        s=scored.loc[start:end];v=s[['strategy','incremental']].to_numpy();means=12*v.mean(0);bounds=[]
        for block in [3,12,24]:
            idx=stationary_indices(len(s),10000,1/block,np.random.default_rng(177100+block));ci=np.quantile(12*v[idx].mean(1),[.025,.975],axis=0)
            bounds.append({'block_months':block,'annual_gross_mean_ci95':ci[:,0].tolist(),'annual_incremental_ci95':ci[:,1].tolist()})
        result[name]={'months':len(s),'annual_arithmetic_gross':float(means[0]),'annual_arithmetic_incremental':float(means[1]),'bootstrap':bounds,'gate':bool((means>0).all() and all(x['annual_gross_mean_ci95'][0]>0 and x['annual_incremental_ci95'][0]>0 for x in bounds)),'max_absolute_QMJ_factor_coefficient':float(s.hedge_weight.abs().max())}
    result.update(validated_strategy=False,leaderboard_admission=False,independent_confirmation=False,limits='Gross zero-investment factors, not funded net CAGR; unknown holdings gross leverage, funding, fees, borrow and margin. Historical revised2022data; later37months; no orders.')
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
