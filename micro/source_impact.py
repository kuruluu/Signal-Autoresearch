"""Signed volume impact transfer on the two registered stock panels."""
import numpy as np
import stock_q4
import stock_revisit as ranks
import range_2022_panel

PLAN="""Exploratory prior-only US stock sector ranks. 2022 and 2023 separate viewed
panels. Same 252-session eligibility and 5-session stride as stock activity.
At 20:00 ET exclude known structural breaks in 63 bars. Require >=16 peers.
Sector median raw close return replaces market. For each stock estimate 60
pairs ending t-1: next sector-excess return on constant, raw return, signed
dollar volume in millions (sign of sector excess). Negative slope expected.
Predict t+1 to t+6 open cash-inclusive returns with estimated slope times
today signed dollar volume. No trading. Delay to t+2 through t+7 on same grid.
Residualize ranks within sector-date against raw return, magnitude, prior
volatility and mean dollar volume, volume surprise, momentum, count surprise,
5-day reversal, slope, signed flow, small-print reversal and large-print trend.
Bound unknown outcome ranks. Each year >=40 dates, >=10 sectors per date.
Require negative median historical gamma, positive standalone IC and lower
conditional rank IC >=.01, both halves positive, every sector deletion positive,
best 3 dates deleted positive, delayed lower IC positive, one-sided centered
circular block p x2 <=.05 per year (4 dates,5000 draws,seed 3041). No strategy
without independent confirmation and separate net-cost ledger registration."""

def features(c,v,n,alt):
    # columns -63..-1 represent t-62 through t
    ret=c[:,1:]/c[:,:-1]-1
    excess=ret-np.median(ret,axis=0)
    dv=c[:,1:]*v[:,1:]/1e6
    flow=np.sign(excess)*dv
    a,b,y=ret[:,:-2],flow[:,:-2],excess[:,1:-1]
    if alt:
        beta=np.array([np.linalg.lstsq(np.column_stack([np.ones(len(u)),u,w]),z,rcond=None)[0][-1]
                       for u,w,z in zip(a,b,y)])
    else:
        a,b,y=[z-z.mean(1,keepdims=True) for z in (a,b,y)]
        residual=b-a*((b*a).sum(1)/(a*a).sum(1))[:,None]
        beta=(residual*y).sum(1)/(residual**2).sum(1)
    r=ret[:,-1]
    volume,count=[np.log(z[:,-1]/z[:,-21:-1].mean(1)) for z in (v,n)]
    controls=[r,abs(r),ret[:,-21:-1].std(1),dv[:,-21:-1].mean(1),volume,c[:,-1]/c[:,-21],
              count,c[:,-1]/c[:,-6],beta,flow[:,-1],-r*np.maximum(count-volume,0),r*np.maximum(volume-count,0)]
    assert np.isfinite(controls).all()
    return beta*flow[:,-1],controls,beta

def weights(score,controls,alt):
    rank=ranks.sr.unit_rank
    x=np.column_stack([np.ones(len(score))]+[rank(a) for a in controls if np.ptp(a)])
    s=rank(score)
    u=s-x@(np.linalg.pinv(x,rcond=1e-10)@s if alt else np.linalg.lstsq(x,s,rcond=1e-10)[0])
    assert np.linalg.norm(u)>1e-8
    return u/np.linalg.norm(u)

def summarize(rows,groups,neg):
    x=np.asarray(rows)
    counts=np.isfinite(x[:,:,1]).sum(1)
    assert counts.min()>=10
    z=np.nanmean(x,1)
    lo=z[:,1]
    n=len(lo)
    assert n>=40 and len(groups)>=10
    idx=(np.random.default_rng(3041).integers(n,size=(5000,(n+3)//4,1))+np.arange(4))%n
    means=lo[idx.reshape(5000,-1)[:,:n]].mean(1)
    p=min(1.,2*(1+int((means>=2*lo.mean()).sum()))/5001)
    worst=float(((np.nansum(x[:,:,1],axis=1,keepdims=True)-np.nan_to_num(x[:,:,1]))/(counts[:,None]-np.isfinite(x[:,:,1]))).mean(0).min())
    halves=[float(v.mean()) for v in np.array_split(lo,2)]
    trim=float(np.sort(lo)[:-3].mean())
    raw,gain,upper,delay=map(float,z.mean(0))
    gamma=float(np.median(neg))
    return dict(n=n,sectors=len(groups),median_gamma=gamma,standalone=raw,gain=gain,upper=upper,
                halves=halves,omit_sector=worst,trim=trim,delay=delay,adjusted_p=p,
                passed=bool(gain>=.01 and p<=.05 and min(-gamma,raw,delay,worst,trim,*halves)>0))

def year(data,year,alt,check):
    days,bars,eligible,cash,actions=data
    assert max(days)<'2024'
    start=days.index(year+'-01-03')
    groups=sorted(eligible[days[start]])
    results=[]
    slopes=[]
    total=missing=0
    for i in range(start,len(days)-7,5):
        check()
        row=[]
        for g in groups:
            names=[s for s in eligible[days[i]][g] if not any(days[i-62]<=d<=days[i] and p<=days[i]
                    for d,p,_ in actions.get(s,()))]
            if len(names)<16:
                continue
            prices=np.array([[(bars[s][t]['c'],bars[s][t]['v'],bars[s][t]['n']) for t in days[i-62:i+1]] for s in names],float)
            assert np.isfinite(prices).all() and prices.min()>0
            score,controls,beta=features(*prices.transpose(2,0,1),alt)
            slopes.extend(beta)
            w=weights(score,controls,alt)
            y,late=[np.array([ranks.sr.outcome(s,days[i+j],days[i+j+5],bars,cash,actions)[0] for s in names],float)
                    for j in (1,2)]
            missing+=int(np.isnan(y).sum())
            total+=len(y)
            row.append((g,[ranks.bounded(ranks.sr.unit_rank(score),y)[0],*ranks.bounded(w,y),ranks.bounded(w,late)[0]]))
        results.append(dict(row))
    common=sorted(set.union(*(set(r) for r in results)))
    return dict(summarize([[r.get(g,[np.nan]*4) for g in common] for r in results],common,slopes),
                cells=sum(map(len,results)),evaluated=total,unknown=missing,excluded=sorted(set(groups)-set(common)))

def run(alt,check):
    out={}
    for y,load in [('2022',range_2022_panel.load),('2023',stock_q4.extension)]:
        data,_=load(check)
        out[y]=year(data,y,alt,check)
        del data
    return out
