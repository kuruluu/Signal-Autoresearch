"""Original Python Table8 paired time-series momentum/historical-mean comparison."""
from pathlib import Path
import hashlib,io,json,sys,zipfile
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p145_native_001'
PACKAGE=ROOT/'research/replication_first/p145_audit/python_package.zip'

def asset_signals(excess,rf):
    r=pd.Series(np.asarray(excess,float));f=pd.Series(np.asarray(rf,float))
    gross_rf=1+f
    momentum=(r+gross_rf).rolling(12).apply(np.prod,raw=True)-gross_rf.rolling(12).apply(np.prod,raw=True)
    historical=r.rolling(400,min_periods=1).mean()
    sign=lambda x:pd.Series(np.where(x>=0,1,np.where(x<0,-1,np.nan)))
    return pd.DataFrame({'tsm_sign':sign(momentum),'tsh_sign':sign(historical),
                         'tsm':sign(momentum)*r.shift(-1),'tsh':sign(historical)*r.shift(-1),
                         'momentum':momentum,'historical':historical})

def aggregate(panel):
    paired=panel.dropna(subset=['tsm','tsh'])
    return paired.groupby('month')[['tsm','tsh']].mean()

def check():
    r=json.loads((OUT/'registration.json').read_text());assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest()==r['package_sha256']

def freeze():
    check();paths=[Path(__file__),ROOT/'tests/test_p145_native.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Synthetic timing/compounding/mean/zero/common-eligibility checks passed before outcomes','hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)

def run():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    with zipfile.ZipFile(PACKAGE) as z:
        frame=pd.read_excel(io.BytesIO(z.read('#Asset_Return.xlsx')),sheet_name='Sheet1')
    frame=frame[frame.YM>=198501]
    assert set(frame.ID.unique())==set(range(1,56))
    summaries=[];panels=[];zeros=0
    for identity,g in frame.groupby('ID'):
        g=g.sort_values('YM');dates=pd.PeriodIndex(pd.to_datetime(g.YM.astype(int).astype(str),format='%Y%m'),freq='M')
        assert dates.equals(pd.period_range(dates[0],dates[-1],freq='M'))
        assert dates[-1]<=pd.Period('2015-12') and np.isfinite(g[['ExRet','Rf']].to_numpy()).all()
        signals=asset_signals(g.ExRet.to_numpy(),g.Rf.to_numpy())
        paired=signals.dropna(subset=['tsm','tsh'])
        summaries.append([identity,paired.tsm.mean()*100,paired.tsh.mean()*100,paired.tsm.mean()/paired.tsm.std(ddof=1),paired.tsh.mean()/paired.tsh.std(ddof=1)])
        zeros+=int(((signals.momentum==0)|(signals.historical==0)).sum())
        signals['month']=dates+1;signals['ID']=identity;panels.append(signals)
    summary=pd.DataFrame(summaries,columns=['ID','TSM_return','TSH_return','TSM_SR','TSH_SR']).set_index('ID')
    with zipfile.ZipFile(PACKAGE) as z:
        saved=pd.read_excel(io.BytesIO(z.read('Table8.xlsx')),usecols='A:E',index_col=0)
    assert list(saved.columns)==list(summary.columns) and list(saved.index)==list(summary.index)
    difference=float(np.max(abs(summary.to_numpy()-saved.to_numpy())))
    monthly=aggregate(pd.concat(panels));spread=(monthly.tsm-monthly.tsh).to_numpy();intervals=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(spread),10000,1/block,np.random.default_rng(145000+block))
        intervals.append({'block_months':block,'mean_monthly_excess_spread_ci95':np.quantile(spread[ix].mean(1),[.025,.975]).tolist()})
    result={'asset_count':55,'aggregate_months':len(monthly),'start':str(monthly.index[0]),'end':str(monthly.index[-1]),'max_abs_saved_table_difference':difference,'numerical_match':difference<=1e-8,'exact_zero_signal_inputs':zeros,'tsm_annual_arithmetic_gross_excess':float(monthly.tsm.mean()*12),'tsh_annual_arithmetic_gross_excess':float(monthly.tsh.mean()*12),'annual_arithmetic_incremental_spread':float(spread.mean()*12),'bootstrap':intervals,'advance':bool(difference<=1e-8 and spread.mean()>0 and all(x['mean_monthly_excess_spread_ci95'][0]>0 for x in intervals)),'strategy_validated':False,'independent_confirmation':False}
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    monthly.to_csv(OUT/'aggregate_returns.csv');summary.to_csv(OUT/'replicated_table.csv')
if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
