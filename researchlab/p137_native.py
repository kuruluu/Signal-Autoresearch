"""Native-data P137 post-LASSO rotation, isolated R engine and frozen audit."""
from pathlib import Path
import hashlib,json,zipfile,subprocess,sys
import pandas as pd
import numpy as np
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research/replication_first/p137_native_001';PACKAGE=ROOT/'research/replication_first/p137_audit/native_package.zip'
RSCRIPT=Path.home()/'.cache/quant-research/R-4.6.2/bin/Rscript.exe'
ENGINE=r'''
.libPaths(c('C:/Users/kuru/.cache/quant-research/R-library-4.6',.libPaths()))
library(glmnet)
if(as.character(packageVersion('glmnet'))!='5.2') stop('Package version drift')
'''
HELPERS=r'''
predictOne = function(x,y,last){
  selected = estimateLassoAicc(x,y)
  indices = which(selected$b != 0)
  if(length(indices)>0){
    fit = lm(y ~ x[,indices])
    prediction = sum(coef(fit)*c(1,last[indices]))
  } else {prediction=mean(y)}
  if(!is.finite(prediction)) stop('Nonfinite forecast')
  return(prediction)
}
rotate = function(prediction,actual){
  ranks=order(prediction)
  mean(actual[ranks[25:30]])-mean(actual[ranks[1:6]])
}
'''
SYNTHETIC=r'''
set.seed(137)
x=matrix(rnorm(180*30),180,30)
y=3*x[,2]-2*x[,7]+rnorm(180,sd=.1)
last=rnorm(30)
selected=estimateLassoAicc(x,y);indices=which(selected$b!=0)
stopifnot(length(indices)>0)
direct=lm(y~x[,indices])
stopifnot(abs(predictOne(x,y,last)-sum(coef(direct)*c(1,last[indices])))<1e-10)
# Future and current outcomes cannot enter training slices.
allx=rbind(x,matrix(rnorm(60),2,30));ally=c(y,1000,2000)
p1=predictOne(allx[1:180,],ally[1:180],allx[181,])
ally[181:182]=-1e6;allx[182,]=1e6
p2=predictOne(allx[1:180,],ally[1:180],allx[181,])
stopifnot(abs(p1-p2)<1e-10)
stopifnot(abs(rotate(rep(0,30),1:30)-24)<1e-12)
stopifnot(abs(rotate(1:30,rep(.01,30)))<1e-12)
fit=glmnet(x,y,nlambda=200)
stopifnot(fit$call$nlambda==200, all(is.finite(fit$lambda)))
writeLines(c('Synthetic checks: OLS refit, prior-only slicing, stable ties, equal legs passed',capture.output(sessionInfo()),capture.output(formals(glmnet))), 'runtime_checks.txt')
cat('Synthetic selection/refit/timing/rotation checks passed\n')
'''
RUN=r'''
industry=read.csv('dataIndustryReturn.csv',check.names=TRUE)
carhart=read.csv('dataCarhart.csv',na.strings='NaN')
industry=industry[industry$Date>=195912 & industry$Date<=201612,]
carhart=carhart[carhart$Date>=195912 & carhart$Date<=201612,]
stopifnot(identical(industry$Date,carhart$Date),nrow(industry)==685,ncol(industry)==31)
rx=as.matrix(industry[,-1])-carhart$RF
stopifnot(all(is.finite(rx)))
y=rx[2:685,];x=rx[1:684,]
pm=matrix(NA,564,30);post=pm;actual=y[121:684,]
for(s in 1:564){
  end=120+s-1
  ys=y[1:end,];xs=x[1:end,];last=x[end+1,]
  pm[s,]=colMeans(ys)
  for(i in 1:30) post[s,i]=predictOne(xs,ys[,i],last)
  if(s%%24==0) {cat(sprintf('Completed %d/564 months\n',s));flush.console()}
}
dates=industry$Date[122:685]
write.csv(data.frame(Date=dates,post), 'post_forecasts.csv',row.names=FALSE)
write.csv(data.frame(Date=dates,pm), 'mean_forecasts.csv',row.names=FALSE)
spreadPost=sapply(1:564,function(i)rotate(post[i,],actual[i,]))
spreadPm=sapply(1:564,function(i)rotate(pm[i,],actual[i,]))
write.csv(data.frame(Date=dates,post=spreadPost,mean=spreadPm,modelLoss=rowMeans((actual-post)^2),meanLoss=rowMeans((actual-pm)^2)),'rotation.csv',row.names=FALSE)
cat('Forecast generation complete\n')
'''

def check():
    r=json.loads((OUT/'registration.json').read_text());assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest()==r['package_sha256'];return r

def prepare():
    check();z=zipfile.ZipFile(PACKAGE);prefix='DataProgramFilesJFDS2019/'
    native=z.read(prefix+'programOutOfSampleForecastAicc.R').decode()
    function=native[native.index('estimateLassoAicc = function'):native.index('# This section loads return data')]
    for name in ['dataIndustryReturn.csv','dataCarhart.csv']:(OUT/name).write_bytes(z.read(prefix+name))
    (OUT/'engine.R').write_text(ENGINE+function+HELPERS+SYNTHETIC+RUN,encoding='utf-8')
    (OUT/'synthetic.R').write_text(ENGINE+function+HELPERS+SYNTHETIC,encoding='utf-8')

def synthetic():
    prepare();subprocess.run([str(RSCRIPT),'--vanilla','synthetic.R'],cwd=OUT,check=True)

def freeze():
    check();paths=[Path(__file__),ROOT/'researchlab/reality_check.py',OUT/'registration.json',OUT/'engine.R',OUT/'synthetic.R',OUT/'runtime_checks.txt',OUT/'dataIndustryReturn.csv',OUT/'dataCarhart.csv']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},'stage':'R synthetic selection/refit/causality/tie/weight checks passed before market forecasts'},f,indent=2)

def run():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    subprocess.run([str(RSCRIPT),'--vanilla','engine.R'],cwd=OUT,check=True)

def evaluate():
    check();f=pd.read_csv(OUT/'rotation.csv');dates=pd.to_datetime(f.Date.astype(str),format='%Y%m').dt.to_period('M')
    assert pd.PeriodIndex(dates).equals(pd.period_range('1970-01','2016-12',freq='M')) and np.isfinite(f).all().all()
    x=f.post.to_numpy()/100;comparison=(f.post-f['mean']).to_numpy()/100;ci=[]
    for b in [3,12,24]:
        idx=stationary_indices(564,10000,1/b,np.random.default_rng(137000+b))
        ci.append({'block_months':b,'annual_arithmetic_spread_ci95':np.quantile(x[idx].mean(1)*12,[.025,.975]).tolist(),'annual_incremental_vs_mean_rotation_ci95':np.quantile(comparison[idx].mean(1)*12,[.025,.975]).tolist()})
    r={'months':564,'annual_arithmetic_gross_spread':float(x.mean()*12),'spread_sharpe':float(x.mean()/x.std(ddof=1)*np.sqrt(12)),'annual_arithmetic_mean_rotation':float(f['mean'].mean()/100*12),'annual_incremental_vs_mean_rotation':float(comparison.mean()*12),'raw_forecast_mse_gain_diagnostic':float(1-f.modelLoss.mean()/f.meanLoss.mean()),'bootstrap':ci,'advance':bool(x.mean()>0 and comparison.mean()>0 and all(v['annual_arithmetic_spread_ci95'][0]>0 and v['annual_incremental_vs_mean_rotation_ci95'][0]>0 for v in ci)),'strategy_validated':False,'exact_original_package_version_replicated':False,'independent_confirmation':False}
    (OUT/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

if __name__=='__main__':{'synthetic':synthetic,'freeze':freeze,'run':run,'evaluate':evaluate}[sys.argv[1]]()
