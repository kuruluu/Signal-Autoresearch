import numpy as np
import pandas as pd


INDUSTRIES=['Agric','Mines','Oil','Stone','Cnstr','Food','Smoke','Txtls','Apprl','Wood','Chair','Paper','Print','Chems','Ptrlm','Rubbr','Lethr','Glass','Metal','MtlPr','Machn','Elctr','Cars','Instr','Manuf','Trans','Phone','TV','Utils','Whlsl','Rtail','Money','Srvc']


def clean(frame):
    f=frame.iloc[:684].copy()
    f.index=pd.DatetimeIndex(pd.to_datetime(dict(year=f.Year.astype(int),month=f.Month.astype(int),day=1))).to_period('M')
    if not f.index.equals(pd.period_range('1946-01','2002-12',freq='M')):raise ValueError('Invalid source calendar')
    return f


def design(f,industry,faithful_reit=False):
    if industry=='Rlest':f=f.loc['1972-01':]
    rf=f['3mtbill'].to_numpy(float);rm=f.vwretd_2005.to_numpy(float)-rf
    r=f[industry].to_numpy(float)-rf
    y=rm[1:].copy()
    if industry=='Rlest' and faithful_reit:
        y-=rf[1:];r=f[industry].to_numpy(float)
    x=np.c_[np.ones(len(f)-1),r[:-1],rm[:-1],f[['INF','DSPR','dpvw','mkt vol']].to_numpy(float)[:-1]]
    if not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError('Missing regressors')
    return y,x


def hac(y,x,lags=12):
    n,k=x.shape
    if np.linalg.matrix_rank(x)!=k:raise ValueError('Singular design')
    b=np.linalg.lstsq(x,y,rcond=None)[0];u=y-x@b;z=x*u[:,None]
    meat=z.T@z
    for j in range(1,lags+1):
        a=z[:-j].T@z[j:];meat+=(1-j/(lags+1))*(a+a.T)
    inv=np.linalg.inv(x.T@x);cov=inv@meat@inv
    if (np.diag(cov)<=0).any():raise ValueError('Invalid variance')
    t=b/np.sqrt(np.diag(cov));r2=1-(u@u)/np.sum((y-y.mean())**2)*(n-1)/(n-k)
    return b,t,float(r2),cov


def holm(p):
    p=np.asarray(p);order=np.argsort(p);a=np.minimum(1,np.maximum.accumulate(p[order]*(len(p)-np.arange(len(p)))))
    out=np.empty_like(a);out[order]=a;return out
