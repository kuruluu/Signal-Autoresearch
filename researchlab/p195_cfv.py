import csv
import io
import numpy as np
import pandas as pd


def daily_section(text, marker=None, columns=None):
    part=text.split(marker,1)[1] if marker else text
    rows=[];started=False
    for row in csv.reader(io.StringIO(part)):
        if row and len(row[0].strip())==8 and row[0].strip().isdigit():
            rows.append(row);started=True
        elif started:break
    if not rows:raise ValueError('No daily observations')
    idx=pd.DatetimeIndex(pd.to_datetime([r[0].strip() for r in rows],format='%Y%m%d'))
    a=np.array([[float(x) for x in r[1:]] for r in rows])
    if idx.has_duplicates or not idx.is_monotonic_increasing or not np.isfinite(a).all() or np.isin(a,[-99.99,-999]).any():
        raise ValueError('Invalid daily data/sentinel/calendar')
    return pd.DataFrame(a/100,index=idx,columns=columns)


def betas(industry,market):
    x=market-market.mean();den=x@x
    if den<=0:raise ValueError('Unidentified market beta')
    return (x[:,None]*(industry-industry.mean(0))).sum(0)/den


def native_quarterly(industry,market):
    out=industry.copy()
    for year in sorted(set(industry.index.year)):
        mask=industry.index.year==year
        y=industry.loc[mask].to_numpy();x=market.loc[mask].to_numpy()
        out.loc[mask]=y-x[:,None]*betas(y,x)
    return np.sqrt((out*out).groupby(out.index.to_period('Q')).sum())


def causal_monthly(industry,market,first='1928-01'):
    if not industry.index.equals(market.index):raise ValueError('Daily alignment mismatch')
    rows=[];months=industry.index.to_period('M')
    for t in pd.period_range(first,str(months[-1]),freq='M'):
        loc=np.flatnonzero(months==t)
        if len(loc)==0 or loc[0]<252:raise ValueError('Missing month or beta warmup')
        k=loc[0];prior=industry.iloc[k-252:k].to_numpy();mx=market.iloc[k-252:k].to_numpy()
        beta=betas(prior,mx);x=market.iloc[loc].to_numpy();y=industry.iloc[loc].to_numpy()
        vol=np.sqrt(((y-x[:,None]*beta)**2).sum(0))
        rows.append((t,vol.mean(),np.sqrt(x@x)))
    p=pd.DataFrame(rows,columns=['month','cfv','market_vol']).set_index('month')
    if not np.isfinite(p.to_numpy()).all() or (p<=0).any().any():raise ValueError('Invalid volatility')
    return np.log(p)


def pc_share(a):
    centered=a-a.mean(0);scale=np.sqrt((centered*centered).sum(0))
    if (scale<=0).any():raise ValueError('Constant volatility series')
    z=centered/scale
    return float(np.linalg.eigvalsh(z.T@z)[-1]/a.shape[1])


def forecast(features):
    if not features.index.equals(pd.period_range(features.index[0],features.index[-1],freq='M')) or not np.isfinite(features.to_numpy()).all():raise ValueError('Invalid feature history')
    own=features.market_vol.to_numpy();cfv=features.cfv.to_numpy();rows=[]
    for i in range(240,len(features)-1):
        y=own[1:i+1];base=np.c_[np.ones(i),own[:i]];expanded=np.c_[base,cfv[:i]]
        b=np.linalg.lstsq(base,y,rcond=None)[0];e=np.linalg.lstsq(expanded,y,rcond=None)[0]
        rows.append((features.index[i+1],own[i+1],np.array([1,own[i]])@b,np.array([1,own[i],cfv[i]])@e,i))
    return pd.DataFrame(rows,columns=['month','actual','baseline','expanded','training_pairs']).set_index('month')
