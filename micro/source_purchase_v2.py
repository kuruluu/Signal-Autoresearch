"""Form 4 purchase transfer. Observed filing dates only."""
from bisect import bisect_right
import json
import math
import numpy as np
import form4_source as src
import stock_q4
import range_2022_panel
import stock_reversal as sr
from source_intake import digest

PIN='61c7217e30de71b2955d1b423da41c3493397c19ee23d59c254d83dc1b563058'
PLAN="""Fixed 2022 and 2023 SEC mirror digest """+PIN+""". Viewed annual stock
cohorts intersect unique CIK candidates in 2018 mapping, alphabetic filing
symbol, direct positive common/ordinary purchases by single officer/director
within 7 days, no swaps. Collapse by issuer and day. Skip ten sessions after
accepted event. First full trading day strictly after filing at 20 ET.
Same-sector three nearest peers by equal-weight percentile ranks of 5/20
day return, prior 20-day risk and dollar volume. Require 252 bars, $5 close,
$1m trailing ADV, no known structural action in 21 sessions. Exclude other
purchase names in previous ten sessions. Activity diagnostic is decision-day
log share volume vs preceding 20 days, less peer mean. Primary is signed
win vs each peer over next open to open five sessions later incl cash.
Unknown comparisons count as losses. Equal date weights. One session delay
and raw price sensitivity. Each year >=75 events, >=40 issuers, >=50 dates,
>=95% pairs resolved, mean win score >=.05, both halves, best three dates
removed, each issuer omitted and both sensitivities positive. One-sided
centered circular 10-session blocks over full calendar with empty sessions,
5000 draws seed 5051, p x2 <=.05. Diagnostic only. No orders or promotion.
Correction w05b: require positive finite decision volume and positive mean
prior volume and finite positive prices. V1 stopped on log zero before
any aggregate was published. Keep original hypotheses and gates."""

def usable(c,v):
    return np.isfinite(c).all() and np.isfinite(v).all() and c.min()>0 and v.min()>=0 and v[-1]>0 and v[1:-1].mean()>0

def controls():
    assert not usable(np.ones(22),np.r_[np.ones(21),0])
    assert usable(np.ones(22),np.ones(22))
    assert bisect_right(['01','04','05'],'01')==1
    assert bisect_right(['01','04','05'],'03')==1
    assert wins(None,.02)==wins(.01,None)==-1 and wins(.02,.01)==1
    for k in (0,1):
        rows=[(i,str(i%60),k,k,k,0,0.,0.) for i in range(120)]
        assert summarize(rows,130)['passed']==bool(k)
    return 'cutoff, missing, null and planted passed'

def wins(a,b):
    return -1 if a is None or b is None else int(a>b)-int(a<b)

def summarize(rows,length):
    day,issuer,z,late,raw,missing,activity,spread=map(np.asarray,zip(*rows))
    def series(mask):
        count=np.bincount(day[mask],minlength=length)
        v=np.bincount(day[mask],weights=z[mask],minlength=length)/np.maximum(1,count)
        return v,count>0
    v,valid=series(day>=0)
    u=v[valid]
    mean=float(u.mean())
    ix=(np.random.default_rng(5051).integers(length,size=(5000,(length+9)//10,1))+np.arange(10))%length
    ix=ix.reshape(5000,-1)[:,:length]
    draws=v[ix].sum(1)/np.maximum(1,valid[ix].sum(1))
    p=min(1.,2*(1+int((draws>=2*mean).sum()))/5001)
    def omit(name):
        values,m=series(issuer!=name)
        return values[m].mean()
    halves=[float(t.mean()) for t in np.array_split(u,2)]
    worst=float(min(map(omit,set(issuer))))
    trim=float(np.sort(u)[:-3].mean())
    def daily(a):
        return float(np.mean([a[day==i].mean() for i in np.unique(day)]))
    coverage=1-float(missing.sum())/(3*len(z))
    return dict(n=len(z),issuers=len(set(issuer)),dates=len(u),coverage=coverage,
                activity=daily(activity),gain=mean,halves=halves,omit=worst,trim=trim,
                delayed=daily(late),raw=daily(raw),adjusted_p=p,resolved_mean_spread=float(np.nanmean(spread)),
                passed=bool(len(z)>=75 and len(set(issuer))>=40 and len(u)>=50 and coverage>=.95
                            and mean>=.05 and p<=.05 and min(*halves,worst,trim,daily(late),daily(raw))>0))

def year_report(data,year,events,alt,check):
    days,bars,_,cash,actions=data
    assert max(days)<'2024'
    roster=src.cohorts.roster(False) if year=='2022' else src.cohorts.original.roster()
    start=days.index(year+'-01-03')
    rows=[]
    last={}
    reported=[(bisect_right(days,d),q) for d,q,c in events if d.startswith(year)]
    cache={}
    for date,s,cik in events:
        if not date.startswith(year):
            continue
        check()
        i=bisect_right(days,date)
        if i+7>=len(days):
            continue
        recent={q for j,q in reported if 0<=i-j<=10}
        if i-last.get(cik,-100)<=10:
            continue
        def features(q):
            if (q,i) in cache:
                return cache[q,i]
            b=bars[q]
            if not all(d in b for d in days[i-251:i+1]) or b[days[i]]['c']<5:
                return None
            if any(days[i-21]<t<=days[i] and posted<=days[i] for t,posted,_ in actions.get(q,())):
                return None
            c,v=np.array([(b[d]['c'],b[d]['v']) for d in days[i-21:i+1]]).T
            if not usable(c,v):
                return None
            adv=np.mean((c*v)[1:-1])
            if adv<1e6:
                return None
            cache[q,i]=(c[-1]/c[-6],c[-1]/c[-21],np.std(c[1:-1]/c[:-2]-1),adv,math.log(v[-1]/v[1:-1].mean()))
            return cache[q,i]
        if features(s) is None:
            continue
        names=[s]+sorted(q for q in roster if roster[q]==roster[s] and q!=s and q not in recent and features(q) is not None)
        if len(names)<4:
            continue
        a=np.array([features(q) for q in names])
        def rank(x):
            if alt:
                return np.array([(x<t).sum()+.5*(x==t).sum() for t in x])
            return np.sign(x[:,None]-x).sum(1)/2
        ranks=np.column_stack([rank(x) for x in a[:,:4].T])
        idx=1+np.argsort(((ranks[1:]-ranks[0])**2).sum(1),kind='stable')[:3]
        last[cik]=i
        values=[]
        for lag,div in [(1,True),(2,True),(1,False)]:
            def outcome(q):
                left,right=days[i+lag],days[i+lag+5]
                if not alt:
                    return sr.outcome(q,left,right,bars,cash if div else {},actions)[0]
                b=bars[q]
                if not all(sr.coverage.usable(b.get(d)) for d in (left,right)) or any(left<t<=right for t,_,_ in actions.get(q,())):
                    return None
                extra=math.fsum(cash.get(q,{}).get(d,0) for d in days[i+lag+1:i+lag+6]) if div else 0
                return (b[right]['o']+extra)/b[left]['o']-1
            x=outcome(s)
            ys=[outcome(names[j]) for j in idx]
            values.append(sum(wins(x,y) for y in ys)/3)
            if lag==1 and div:
                missing=sum(x is None or y is None for y in ys)
                spread=x-np.mean(ys) if not missing else np.nan
        rows.append((i-start,str(cik),*values,missing,a[0,-1]-a[idx,-1].mean(),spread))
    return summarize(rows,len(days)-start)

def run(alt,check):
    frozen=json.loads(src.CACHE.read_text())
    assert digest(frozen)==PIN
    out={}
    for y,load in [('2022',range_2022_panel.load),('2023',stock_q4.extension)]:
        data,_=load(check)
        out[y]=year_report(data,y,frozen['events'],alt,check)
        del data
    return out
