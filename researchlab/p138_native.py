"""Registered original one-month short-interest forecast replication."""
from pathlib import Path
import io,json,zipfile,hashlib,sys
import numpy as np
import pandas as pd
from .p138_short_interest import standardized_linear_residual
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p138_native_001'
PACKAGE=ROOT/'research/replication_first/p138_audit/native_package.zip';PREFIX='JFE_2015-0937_data_program_files/'

def forecasts(log_interest,returns,initial=204):
    interest=np.asarray(log_interest,float);r=np.asarray(returns,float)
    if interest.shape!=r.shape or interest.ndim!=1 or not np.isfinite(interest).all() or not np.isfinite(r).all():raise ValueError('Invalid observations')
    prediction=[];mean=[]
    for k in range(initial,len(r)):
        sii=standardized_linear_residual(interest[:k])
        design=np.column_stack([np.ones(k-1),sii[:-1]])
        beta=np.linalg.lstsq(design,r[1:k],rcond=None)[0]
        prediction.append(float(beta[0]+beta[1]*sii[-1]));mean.append(float(r[:k].mean()))
    return np.array(prediction),np.array(mean)

def check():
    r=json.loads((OUT/'registration.json').read_text())
    for p,h in r['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    return r

def freeze():
    check();paths=[Path(__file__),ROOT/'tests/test_p138_native.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'Synthetic prior-only forecasting/refit/baseline checks passed before native outcomes'},f,indent=2)

def main():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    z=zipfile.ZipFile(PACKAGE);wb=z.read(PREFIX+'Returns_short_interest_data.xlsx')
    si=pd.read_excel(io.BytesIO(wb),sheet_name='Short interest',header=None,usecols='A:B',skiprows=1,nrows=504)
    gw=pd.read_excel(io.BytesIO(wb),sheet_name='GW variables',header=None,usecols='A,K,Q',skiprows=1224,nrows=505)
    expected=pd.period_range('1973-01','2014-12',freq='M')
    assert pd.PeriodIndex(pd.to_datetime(si.iloc[:,0].astype(int).astype(str),format='%Y%m'),freq='M').equals(expected)
    assert pd.PeriodIndex(pd.to_datetime(gw.iloc[:,0].astype(int).astype(str),format='%Y%m'),freq='M').equals(pd.period_range('1972-12','2014-12',freq='M'))
    interest=si.iloc[:,1].to_numpy(float);bill=gw.iloc[:-1,1].to_numpy(float);stock=gw.iloc[1:,2].to_numpy(float)
    assert (interest>0).all() and (bill>-1).all() and (stock>-1).all()
    r=np.log1p(stock)-np.log1p(bill);pred,mean=forecasts(np.log(interest),r);assert len(pred)==300
    actual=r[204:];model_mse=float(np.square(actual-pred).mean());mean_mse=float(np.square(actual-mean).mean());r2=100*(1-model_mse/mean_mse)
    # Only the registered one-month SII scalar, not other models/horizons.
    saved=pd.read_excel(io.BytesIO(z.read(PREFIX+'Returns_short_interest_results.xlsx')),sheet_name='R2OS statistics',header=None,usecols='B',skiprows=16,nrows=1)
    target=float(saved.iloc[0,0]);loss=np.square(actual-mean)-np.square(actual-pred);intervals=[]
    for block in [3,12,24]:
        ix=stationary_indices(300,10000,1/block,np.random.default_rng(138000+block))
        intervals.append({'block_months':block,'mean_loss_improvement_ci95':np.quantile(loss[ix].mean(1),[.025,.975]).tolist()})
    match=abs(r2-target)<=1e-8
    result={'forecast_months':300,'r2os_percentage_points':r2,'author_saved_target':target,'abs_difference_pp':abs(r2-target),'numerical_match':match,'model_mse':model_mse,'mean_mse':mean_mse,'bootstrap':intervals,'advance':bool(match and model_mse<mean_mse and all(v['mean_loss_improvement_ci95'][0]>0 for v in intervals)),'strategy_validated':False,'independent_confirmation':False}
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
    pd.DataFrame({'actual':actual,'model':pred,'mean':mean},index=pd.period_range('1990-01','2014-12',freq='M')).to_csv(OUT/'forecast_panel.csv')

if __name__=='__main__':freeze() if '--freeze' in sys.argv else main()
