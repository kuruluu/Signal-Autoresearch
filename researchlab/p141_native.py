"""Frozen native C-ENet replication; R glmnet engine, isolated original inputs."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,zipfile
import numpy as np
import pandas as pd
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p141_native_001'
PACKAGE=ROOT/'research/replication_first/p141_audit/native_package.zip'
RSCRIPT=Path.home()/'.cache/quant-research/R-4.6.2/bin/Rscript.exe'
PREFIX='Replication code-20200266/'
HEADER=r"""
.libPaths(c('C:/Users/kuru/.cache/quant-research/R-library-4.6',.libPaths()))
library(glmnet)
stopifnot(as.character(packageVersion('glmnet'))=='5.2')
"""
HELPERS=r"""
fillMissing=function(x){
  for(t in 1:nrow(x)){
    m=mean(x[t,],na.rm=TRUE)
    if(!is.finite(m)) stop('All-missing predictor row')
    x[t,is.na(x[t,])]=m
  }
  x
}
uni=function(x,y){
  k=length(y)
  sapply(1:ncol(x),function(j){
    fit=lm(y[-1] ~ x[-k,j])
    sum(c(1,x[k,j])*coef(fit))
  })
}
combine=function(current,slopes,baseline){
  indices=which(slopes!=0)
  if(length(indices)>0) mean(current[indices]) else baseline
}
construct=function(x,y,initial=120,hold=60){
  n=length(y);p=n-initial
  # Final-month predictors never enter any forecast in this evaluation.
  x[1:(n-1),]=fillMissing(x[1:(n-1),,drop=FALSE])
  all=matrix(NA,p,ncol(x));pred=rep(NA,p);pm=pred;counts=pred
  for(s in 1:p){
    k=initial+s-1
    all[s,]=uni(x[1:k,,drop=FALSE],y[1:k])
    if(s>hold){
      fit=estimateEnetAicc(all[1:(s-1),,drop=FALSE],y[(initial+1):k],lb=0)
      pm[s]=mean(y[1:k])
      pred[s]=combine(all[s,],fit$b[-1],pm[s])
      counts[s]=sum(fit$b[-1]!=0)
    }
  }
  keep=(hold+1):p
  data.frame(target=(initial+hold+1):n,model=pred[keep],mean=pm[keep],selected=counts[keep])
}
"""
SYNTHETIC=r"""
set.seed(141)
x=matrix(rnorm(90*8),90,8);y=rnorm(90)
x[3,2]=NA
filled=fillMissing(x)
stopifnot(abs(filled[3,2]-mean(x[3,-2]))<1e-12)
a=construct(x,y,30,15)
y[46:90]=1e6;x[46:90,]=1e6
b=construct(x,y,30,15)
stopifnot(abs(a$model[1]-b$model[1])<1e-10,abs(a$mean[1]-b$mean[1])<1e-10)
stopifnot(combine(c(10,20,90),c(2,9,0),-1)==15)
stopifnot(combine(c(10,20,90),c(0,0,0),-1)==-1)
stopifnot(a$target[1]==46)
set.seed(143);xx=matrix(rnorm(60*4),60,4);yy=rnorm(60)
aa=construct(xx,yy,30,15);xx[60,]=NA
bb=construct(xx,yy,30,15)
stopifnot(max(abs(aa$model-bb$model))<1e-12)
xx[59,]=NA
stopifnot(inherits(try(construct(xx,yy,30,15),silent=TRUE),'try-error'))
set.seed(142);x=matrix(rnorm(100*6),100,6);y=2*x[,2]+rnorm(100)
fit=glmnet(x,y,alpha=.5,nlambda=200,lower.limits=0)
beta=coef(fit)
loss=colSums((y-cbind(1,x)%*%beta)^2)
aicc=100*log(loss/100)+2*fit$df*100/(100-fit$df-1)
chosen=estimateEnetAicc(x,y,0)
stopifnot(chosen$minIndex==which.min(aicc),max(abs(chosen$b-beta[,which.min(aicc)]))<1e-12)
writeLines(c('Synthetic timing, imputation, equal combination, fallback, AICc checks passed',capture.output(sessionInfo())), 'runtime_checks.txt')
cat('Synthetic checks passed\n')
"""
RUN=r"""
x=as.matrix(read.csv('anomalies.csv',check.names=FALSE)[,-1])
y=read.csv('market.csv')$marketRx
stopifnot(nrow(x)==576,ncol(x)==100,length(y)==576)
result=construct(x,y)
stopifnot(nrow(result)==396,all(is.finite(result$model)))
write.csv(result,'computed.csv',row.names=FALSE)
cat('Completed396 native forecasts\n')
"""
def check():
    r=json.loads((OUT/'registration.json').read_text())
    assert hashlib.sha256(PACKAGE.read_bytes()).hexdigest()==r['package_sha256']

def prepare():
    check()
    with zipfile.ZipFile(PACKAGE) as z:
        source=z.read(PREFIX+'programMain.R').decode()
        function=source[source.index('estimateEnetAicc = function'):source.index('computeR2os = function')]
        frames=[]
        for name in ['dataMarketRx.xlsx','dataLongShortMissing.xlsx']:
            frames.append(pd.read_excel(io.BytesIO(z.read(PREFIX+'Data/'+name))))
    dates=pd.period_range('1970-01','2017-12',freq='M')
    for frame in frames:
        assert pd.PeriodIndex(pd.to_datetime(frame.iloc[:,0].astype(str),format='%Y%m%d'),freq='M').equals(dates)
        frame.iloc[:,1:]=frame.iloc[:,1:]*100
    assert frames[1].shape==(576,101)
    frames[0].to_csv(OUT/'market.csv',index=False)
    frames[1].to_csv(OUT/'anomalies.csv',index=False)
    for name,tail in [('synthetic.R',SYNTHETIC),('engine.R',RUN)]:
        (OUT/name).write_text(HEADER+function+HELPERS+tail)

def synthetic():
    prepare()
    subprocess.run([str(RSCRIPT),'--vanilla','synthetic.R'],cwd=OUT,check=True)

def freeze():
    check()
    paths=[Path(__file__),OUT/'registration.json',ROOT/'researchlab/reality_check.py']+[OUT/n for n in ['engine.R','synthetic.R','runtime_checks.txt','market.csv','anomalies.csv']]
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Synthetic checks passed before native forecast comparison','hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)

def run():
    check()
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    subprocess.run([str(RSCRIPT),'--vanilla','engine.R'],cwd=OUT,check=True)

def evaluate():
    computed=pd.read_csv(OUT/'computed.csv')
    with zipfile.ZipFile(PACKAGE) as z:
        saved=pd.read_csv(io.BytesIO(z.read(PREFIX+'Forecast/forecastLongShortHorizon01All.csv')),usecols=['date','Cenet'])
    dates=pd.period_range('1985-01','2017-12',freq='M')
    assert pd.PeriodIndex(pd.to_datetime(saved['date']),freq='M').equals(dates)
    assert np.array_equal(computed.target,np.arange(181,577))
    y=pd.read_csv(OUT/'market.csv').marketRx.to_numpy()[180:]
    loss=(y-computed['mean'].to_numpy())**2-(y-computed.model.to_numpy())**2
    difference=float(np.max(np.abs(computed.model-saved.Cenet)))
    mse=float(np.mean((y-computed.model)**2));baseline=float(np.mean((y-computed['mean'])**2))
    intervals=[]
    for block in [3,12,24]:
        ix=stationary_indices(len(y),10000,1/block,np.random.default_rng(141000+block))
        intervals.append({'block_months':block,'mean_loss_improvement_ci95':np.quantile(loss[ix].mean(1),[.025,.975]).tolist()})
    result={'forecast_months':396,'max_abs_forecast_difference_percentage_return':difference,'numerical_match':difference<=1e-6,'r2os_percentage_points':100*(1-mse/baseline),'bootstrap':intervals,'advance':bool(difference<=1e-6 and mse<baseline and all(v['mean_loss_improvement_ci95'][0]>0 for v in intervals)),'strategy_validated':False,'independent_confirmation':False}
    (OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':
    {'synthetic':synthetic,'freeze':freeze,'run':run,'evaluate':evaluate}[sys.argv[1]]()
