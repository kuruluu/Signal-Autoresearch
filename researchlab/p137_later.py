"""Registered consistent-vintage post-publication P137 follow-up."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys
import pandas as pd
import numpy as np
from .p137_native import ENGINE,HELPERS,SYNTHETIC,RSCRIPT
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p137_later_001'
RUN=r'''
industry=read.csv('industry_monthly.csv',check.names=TRUE)
cash=read.csv('rf_monthly.csv')
stopifnot(identical(industry$Date,cash$Date))
dates=as.integer(gsub('-','',industry$Date))
keep=dates>=195912 & dates<=202202
rx=as.matrix(industry[keep,-1])-cash$RF[keep]
dates=dates[keep];stopifnot(nrow(rx)==747,ncol(rx)==30,all(is.finite(rx)))
y=rx[2:nrow(rx),];x=rx[1:(nrow(rx)-1),];targetDates=dates[-1]
whichLater=which(targetDates>=201908 & targetDates<=202202)
stopifnot(length(whichLater)==31,whichLater[1]==716)
post=matrix(NA,31,30);pm=post;actual=y[whichLater,]
for(s in 1:31){
  k=whichLater[s];ys=y[1:(k-1),];xs=x[1:(k-1),];last=x[k,]
  pm[s,]=colMeans(ys)
  for(i in 1:30) post[s,i]=predictOne(xs,ys[,i],last)
  if(s%%6==0){cat(sprintf('Completed %d/31 later months\n',s));flush.console()}
}
write.csv(data.frame(Date=targetDates[whichLater],post),'post_forecasts.csv',row.names=FALSE)
write.csv(data.frame(Date=targetDates[whichLater],pm),'mean_forecasts.csv',row.names=FALSE)
spreadPost=sapply(1:31,function(i)rotate(post[i,],actual[i,]))
spreadPm=sapply(1:31,function(i)rotate(pm[i,],actual[i,]))
write.csv(data.frame(Date=targetDates[whichLater],post=spreadPost,mean=spreadPm,modelLoss=rowMeans((actual-post)^2),meanLoss=rowMeans((actual-pm)^2)),'rotation.csv',row.names=FALSE)
cat('Later forecasts complete\n')
'''

def check():
    r=json.loads((OUT/'registration.json').read_text())
    for p,h in r['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    return r

def prepare():
    check();a=ROOT/'research/replication_first/p137_audit/native_package.zip';z=zipfile.ZipFile(a)
    t=z.read('DataProgramFilesJFDS2019/programOutOfSampleForecastAicc.R').decode();function=t[t.index('estimateLassoAicc = function'):t.index('# This section loads return data')]
    for name in ['industry_monthly.csv','rf_monthly.csv']:(OUT/name).write_bytes((ROOT/'research/replication_first/p137_later_inputs'/name).read_bytes())
    (OUT/'engine.R').write_text(ENGINE+function+HELPERS+SYNTHETIC+RUN)
    (OUT/'synthetic.R').write_text(ENGINE+function+HELPERS+SYNTHETIC)
    subprocess.run([str(RSCRIPT),'--vanilla','synthetic.R'],cwd=OUT,check=True)
    paths=[Path(__file__),ROOT/'researchlab/p137_native.py',ROOT/'researchlab/reality_check.py',OUT/'registration.json',OUT/'engine.R',OUT/'runtime_checks.txt',OUT/'industry_monthly.csv',OUT/'rf_monthly.csv']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'Same native synthetic checks passed before later outcomes'},f,indent=2)

def run():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    subprocess.run([str(RSCRIPT),'--vanilla','engine.R'],cwd=OUT,check=True)

def evaluate():
    check();f=pd.read_csv(OUT/'rotation.csv');dates=pd.to_datetime(f.Date.astype(str),format='%Y%m').dt.to_period('M')
    assert pd.PeriodIndex(dates).equals(pd.period_range('2019-08','2022-02',freq='M')) and np.isfinite(f).all().all()
    x=f.post.to_numpy()/100;d=(f.post-f['mean']).to_numpy()/100;ci=[]
    for b in [3,12,24]:
        ix=stationary_indices(31,10000,1/b,np.random.default_rng(137100+b))
        ci.append({'block_months':b,'annual_arithmetic_spread_ci95':np.quantile(x[ix].mean(1)*12,[.025,.975]).tolist(),'annual_incremental_vs_mean_rotation_ci95':np.quantile(d[ix].mean(1)*12,[.025,.975]).tolist()})
    r={'months':31,'annual_arithmetic_gross_spread':float(x.mean()*12),'spread_sharpe':float(x.mean()/x.std(ddof=1)*np.sqrt(12)),'annual_arithmetic_mean_rotation':float(f['mean'].mean()/100*12),'annual_incremental_vs_mean_rotation':float(d.mean()*12),'raw_forecast_mse_gain_diagnostic':float(1-f.modelLoss.mean()/f.meanLoss.mean()),'bootstrap':ci,'advance':bool(x.mean()>0 and d.mean()>0 and all(v['annual_arithmetic_spread_ci95'][0]>0 and v['annual_incremental_vs_mean_rotation_ci95'][0]>0 for v in ci)),'strategy_validated':False,'independent_confirmation':False,'short_sample_limit':True}
    (OUT/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

if __name__=='__main__':{'prepare':prepare,'run':run,'evaluate':evaluate}[sys.argv[1]]()
