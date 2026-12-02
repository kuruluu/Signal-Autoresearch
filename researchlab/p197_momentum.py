import io
import numpy as np
import pandas as pd


def deciles(data):
    f=pd.read_csv(io.BytesIO(data),sep=r'\s+',header=None,names=['date','decile','ret','me','n'])
    f['date']=pd.to_datetime(f.date.astype(str),format='%Y%m%d')
    if f.duplicated(['date','decile']).any() or not np.isfinite(f[['ret','me','n']]).all().all() or (f.ret<=-1).any():
        raise ValueError('Invalid decile observations')
    a=f.pivot(index='date',columns='decile',values='ret')
    if list(a.columns)!=list(range(1,11)) or a.isna().any().any():raise ValueError('Incomplete decile panel')
    return a


def features(month_wml,day_wml,market_month,market_day,first='1928-07'):
    if not day_wml.index.equals(market_day.loc[day_wml.index[0]:day_wml.index[-1]].index):
        raise ValueError('Daily calendar mismatch')
    rows=[]
    for t in pd.period_range(first,str(month_wml.index[-1]),freq='M'):
        prior_months=pd.period_range(t-24,t-1,freq='M')
        mm=market_month.reindex(prior_months)
        end=t.start_time
        dd=market_day.loc[market_day.index<end].iloc[-126:]
        ww=day_wml.loc[day_wml.index<end].iloc[-126:]
        if mm.isna().any() or len(dd)!=126 or not dd.index.equals(ww.index):raise ValueError('Insufficient prior history')
        v=ww.var(ddof=1)*252
        x=float(np.prod(1+mm)<1)*dd.var(ddof=1)*252
        rows.append((t,float(month_wml.loc[t]),x,v))
    f=pd.DataFrame(rows,columns=['month','wml','x','variance']).set_index('month')
    if not np.isfinite(f).all().all() or (f.variance<=0).any():raise ValueError('Invalid features')
    return f


def dynamic(f):
    rows=[]
    for i in range(1,len(f)):
        prior=f.iloc[:i];cur=f.iloc[i]
        if prior.x.nunique()==1:
            mu=prior.wml.mean()
        else:
            b=np.linalg.lstsq(np.c_[np.ones(i),prior.x],prior.wml,rcond=None)[0]
            mu=float(np.array([1,cur.x])@b)
        weights=np.array([1,1/np.sqrt(cur.variance),1/cur.variance,mu/cur.variance])
        rows.append((f.index[i],*weights,* (weights*cur.wml)))
    return pd.DataFrame(rows,columns=['month','w_static','w_cvol','w_inversevar','w_dynamic','static','cvol','inversevar','dynamic']).set_index('month')


def sharpe(a):
    return np.asarray(a).mean(axis=0)/np.asarray(a).std(axis=0,ddof=1)*np.sqrt(12)
