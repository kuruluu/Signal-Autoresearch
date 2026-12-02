"""Registered original author-supplied EM factor summary, not holdings reconstruction."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p154_author_001'
DATA=ROOT/'research/replication_first/p154_audit/author_factor_2012.xls'
def check():
    for p,h in json.loads((OUT/'registration.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h

def freeze():
    check();paths=[Path(__file__),OUT/'registration.json',ROOT/'researchlab/reality_check.py']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Original author558monthfactor/date/unit/target/gate code frozen before return outcomes','hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)

def run():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    f=pd.read_excel(DATA,sheet_name='Sheet1',header=None,skiprows=2,usecols='A:C',nrows=558)
    dates=pd.PeriodIndex(pd.to_datetime(f.iloc[:,0].astype(int).astype(str),format='%Y%m%d'),freq='M')
    assert dates.equals(pd.period_range('1963-07','2009-12',freq='M'))
    # Native CRSP month codes are opaque; calendar dates establish the epoch.
    expected=np.arange(452,1010)
    assert np.array_equal(f.iloc[:,1].to_numpy(),expected)
    x=f.iloc[:,2].to_numpy(float);assert np.isfinite(x).all()
    annual=float(x.mean()*12);difference=abs(annual*100-5.28);ci=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(x),10000,1/block,np.random.default_rng(154000+block))
        ci.append({'block_months':block,'annual_arithmetic_mean_ci95':np.quantile(x[ix].mean(1)*12,[.025,.975]).tolist()})
    result={'months':len(x),'annual_arithmetic_gross_premium':annual,'published_target_percentage_points':5.28,'abs_difference_percentage_points':difference,'summary_match':difference<=.10,'sharpe':float(x.mean()/x.std(ddof=1)*np.sqrt(12)),'bootstrap':ci,'original_aggregate_gate':bool(difference<=.10 and x.mean()>0 and all(v['annual_arithmetic_mean_ci95'][0]>0 for v in ci)),'raw_holdings_replication':False,'strategy_validated':False,'independent_confirmation':False}
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
