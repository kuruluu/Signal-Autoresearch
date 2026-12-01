"""P136 native pooled historical-mean plus US forecast, branch one only."""
from pathlib import Path
import io,json,hashlib,sys,zipfile,re
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p136_native_001';PACKAGE=ROOT/'research/replication_first/p136_audit/native_package.zip'
COUNTRIES=['AUS','CAN','FRA','DEU','ITA','JPN','NLD','SWE','CHE','GBR']

def pooled_forecasts(returns,us_excluded,initial=59):
    y=np.asarray(returns,float);u=np.asarray(us_excluded,float)
    if y.ndim!=2 or len(y)!=len(u) or not np.isfinite(y).all() or not np.isfinite(u).all():raise ValueError('Invalid panel')
    predictions=[];baseline=[]
    for k in range(initial,len(y)):
        train=y[1:k];x=u[:k-1];dx=x-x.mean();demeaned=train-train.mean(0)
        denominator=y.shape[1]*np.square(dx).sum()
        if denominator<=0:raise ValueError('Constant predictor')
        slope=float((dx[:,None]*demeaned).sum()/denominator)
        intercept=train.mean(0)-slope*x.mean()
        predictions.append(intercept+slope*u[k-1]);baseline.append(y[:k].mean(0))
    return np.asarray(predictions),np.asarray(baseline)

def matrix(z,name):
    t=z.read(name).decode('utf-8');body=t[t.index('[')+1:t.rindex(']')]
    rows=[np.fromstring(line.strip().rstrip(';'),sep=' ') for line in body.splitlines() if line.strip()]
    a=np.stack(rows)
    if a.shape!=(371,11) or not np.isfinite(a).all():raise ValueError('Unexpected native matrix')
    return a

def check():
    r=json.loads((OUT/'registration.json').read_text());assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest()==r['package_sha256'];return r

def freeze():
    check();paths=[Path(__file__),ROOT/'tests/test_p136_native.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'Synthetic prior-only, stacked-OLS and baseline tests passed before forecast results'},f,indent=2)

def main():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    z=zipfile.ZipFile(PACKAGE);a=matrix(z,'Data_1980_2010_equity_premium_GFD.m');e=matrix(z,'Data_1980_2010_equity_premium_GFD_exclude_last_day.m')
    y=a[:,:10];pred,mean=pooled_forecasts(y,e[:,-1]);actual=y[59:];assert actual.shape==(312,10)
    lm=np.square(actual-pred);lb=np.square(actual-mean);r2=100*(1-lm.mean(0)/lb.mean(0));loss=(lb-lm).mean(1)
    # Only preregistered author output cells, not other model performances.
    book=pd.read_excel(io.BytesIO(z.read('Returns_international_results_1980_2010.xls')),sheet_name='Out-of-sample R-squared',header=None,usecols='E',skiprows=2,nrows=37)
    target=book.iloc[::4,0].astype(float).to_numpy();assert len(target)==10
    intervals=[]
    for block in [3,12,24]:
        idx=stationary_indices(312,10000,1/block,np.random.default_rng(136000+block))
        intervals.append({'block_months':block,'paths':10000,'mean_squared_error_improvement_ci95':np.quantile(loss[idx].mean(1),[.025,.975]).tolist()})
    difference=np.abs(r2-target);match=bool((difference<=.0051).all());gain=float(1-lm.mean()/lb.mean())
    result={'forecast_months':312,'countries':COUNTRIES,'r2os_percentage_points':r2.tolist(),'author_saved_targets':target.tolist(),'max_abs_difference_pp':float(difference.max()),'numerical_match':match,'aggregate_raw_mse_gain':gain,'bootstrap':intervals,'advance':bool(match and gain>0 and all(v['mean_squared_error_improvement_ci95'][0]>0 for v in intervals)),'strategy_validated':False,'independent_confirmation':False,'scope':'Single native pooledHA_USA forecast branch only'}
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    pd.DataFrame(pred,columns=COUNTRIES,index=pd.period_range('1985-01','2010-12',freq='M')).to_csv(OUT/'forecasts.csv')

if __name__=='__main__':freeze() if '--freeze' in sys.argv else main()
