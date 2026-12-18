"""w02. Predict quoted width, never assume it equals effective cost."""
import math
import numpy as np
import stock_quote_transfer as history
import stock_q4
import range_2022_panel

PLAN="""Viewed 2022 and 2023 separately, pinned stockquote matched stock cohorts.
After decision close predict next session log quoted half-width bps just before
09:35 Eastern. No orders, fills or realized costs. Valid SIP snapshots only.
Prior quote four sessions before decision. Baseline intercept, log price, log
width, log min depth, log1p updates, absolute imbalance plus trailing mean
log range and log dollar volume. Add AR2 mean over 20 adjacent pairs through
decision close, bps, positive slope. Stress all bars one session older.
First half fit expanding monthly OLS, only labels strictly before decision.
Second half equal-date MSE. Each year require 80% usable rows, 500 train,
500 test, 60 dates, >=1% gain, positive slope all fits, both quarters,
delayed gain, every stock and best-five-date deletion positive. Centered
circular block 5 dates 5000 draws seed 2202 one-sided p x2 <=.05 both years.
Failure of coverage blocks inference. Retain descriptive losses without p values. No promotion without new confirmation."""

def chl(prices,alt=False):
    if alt:
        m=[(math.log(h)+math.log(l))/2 for h,l,c in prices]
        return 20000*math.fsum(math.sqrt(max(0,(math.log(c)-m[i])*(math.log(c)-m[i+1])))
                               for i,(_,_,c) in enumerate(prices[:-1]))/(len(m)-1)
    h,l,c=np.log(prices).T
    center=(h+l)*.5
    return 2e4*np.sqrt(np.maximum(0,(c-center)[:-1]*(c[:-1]-center[1:]))).mean()

def controls():
    rng=np.random.default_rng(2202)
    s=rng.choice([-1,1],size=21)
    p=np.exp(np.column_stack([s*0+.01,s*0-.01,s*.001]))
    for alt in (False,True):
        assert abs(chl(p,alt)-20)<1e-7 and abs(chl(p*101,alt)-20)<1e-7
        assert chl(np.ones_like(p),alt)==0
    return 'fixed midpoint symmetric bounce 20bp and zero recovered'

def panel(year,check):
    if year=='2022':
        source=history.src
        assert (source.ROOT/'digest.txt').read_text()==history.VINTAGE
        data,_=range_2022_panel.load(check)
    else:
        assert year=='2023'
        source=history.audit.src
        data,_=stock_q4.extension(check)
    days,bars,_,_,actions=data
    assert max(days)<'2024'
    quotes=history.audit.reconstruct(check,source)
    return days,bars,actions,quotes

def records(data,delay,alt,check):
    days,bars,actions,quotes=data
    rows=[]
    for j,((day,s),(decision,x,y)) in enumerate(sorted(quotes.items())):
        if j%200==0:
            check()
        if x is None or y is None:
            continue
        i=days.index(decision)
        assert days[i+1]==day
        end=i-delay
        window=days[end-20:end+1]
        if len(window)!=21 or any(window[0]<=t<=decision and posted<=decision for t,posted,_ in actions.get(s,())):
            continue
        b=[bars[s].get(t) for t in window]
        if not all(r and r['v']>0 and 0<r['l']<=r['c']<=r['h'] for r in b):
            continue
        f=chl([(r['h'],r['l'],r['c']) for r in b],alt)
        width=np.mean([math.log(r['h']/r['l']) for r in b])
        volume=math.log(np.mean([r['c']*r['v'] for r in b]))
        rows.append((day,decision,s,[*x,width,volume,f],y))
    return rows

def evaluate(rows,total,alt):
    dates,decision,names,x,y=map(np.asarray,zip(*rows))
    months=np.array([int(d[5:7]) for d in dates])
    test=months>=7
    if min(test.sum(),(~test).sum())<500 or len(np.unique(dates[test]))<60:
        raise ValueError('coverage blocked')
    loss=np.zeros((len(rows),2))
    slopes=[]
    for month in range(7,13):
        mask=months==month
        train=dates<min(decision[mask])
        assert max(dates[train])<min(decision[mask]) and train.sum()>=500
        for i,a in enumerate([x[:,:-1],x]):
            if alt:
                q,r=np.linalg.qr(a[train])
                beta=np.linalg.solve(r,q.T@y[train])
            else:
                beta=np.linalg.lstsq(a[train],y[train],rcond=None)[0]
            loss[mask,i]=(a[mask]@beta-y[mask])**2
        slopes.append(float(beta[-1]))
    idx=np.flatnonzero(test)
    d,groups=np.unique(dates[test],return_inverse=True)
    n=len(d)
    def bydate(mask):
        ids=groups[mask]
        count=np.bincount(ids,minlength=n)
        return np.array([np.bincount(ids,weights=l[mask],minlength=n)[count>0]/count[count>0]
                         for l in loss[idx].T])
    def gain(pair):
        u,v=pair
        return float(1-v.sum()/u.sum())
    daily=bydate(np.ones(len(idx),bool))
    diff=daily[0]-daily[1]
    sample=(np.random.default_rng(2202).integers(n,size=(5000,(n+4)//5,1))+np.arange(5))%n
    p=(1+(diff[sample.reshape(5000,-1)[:,:n]].mean(1)>=2*diff.mean()).sum())/5001
    return dict(gain=gain(daily),n=len(idx),dates=n,coverage=len(rows)/total,
                min_slope=min(slopes),coverage_ok=len(rows)>=.8*total,adjusted_p=min(1.,float(2*p)) if len(rows)>=.8*total else None,
                quarters=[gain(daily[:,mask]) for mask in (d<d[0][:4]+'-10',d>=d[0][:4]+'-10')],
                omit_five=gain(np.delete(daily,np.argsort(-diff)[:5],axis=1)),
                omit_stock=min(gain(bydate(names[idx]!=s)) for s in np.unique(names[idx])))

def run(alt,check):
    result={}
    for year in ('2022','2023'):
        data=panel(year,check)
        a,b=[evaluate(records(data,i,alt,check),len(data[-1]),alt) for i in (0,1)]
        a['delayed']=b['gain']
        a['passed']=bool(a['coverage_ok'] and b['coverage_ok'] and a['gain']>=.01 and a['adjusted_p']<=.05 and
                         min(a['min_slope'],a['delayed'],a['omit_five'],a['omit_stock'],*a['quarters'])>0)
        result[year]=a
        del data
    return result
