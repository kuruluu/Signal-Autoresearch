"""Prior-only stock panel extensions with unknown endpoints retained."""
import json
import numpy as np
import stock_reversal as sr
import discovery

NAMES=("P02_momentum","P06_proximity","P19_P172_low_beta","P28_low_volatility")


def bounded(weights,returns):
    ok=np.isfinite(returns)
    if ok.all():
        return np.array([weights@sr.unit_rank(returns)]*2)
    obs=returns[ok]
    wins=np.sign(obs[:,None]-obs).sum(1)
    center=weights[ok]@wins/2
    free=weights[~ok]
    radius=np.abs(free[:,None]-weights[None,ok]).sum()/2+np.abs(free[:,None]-free).sum()/4
    n=len(returns)
    limits=[a/b for a in (center-radius,center+radius) for b in (np.linalg.norm(wins)/2,np.sqrt((n**3-n)/12))]
    return np.clip([min(limits),max(limits)],-1,1)


def features(rows,days,i,market):
    closes=[rows[d]["c"] for d in days[i-251:i+1]]
    opens=np.array([rows[d]["o"] for d in days[i-60:i+1]])
    ret=opens[1:]/opens[:-1]-1
    centered=market-market.mean()
    return [closes[-1]/closes[-21],closes[-1]/closes[-127],closes[-1]/max(closes),
            -float(centered@ret/(centered@centered)),-float(ret.std())]


def run(observer=None):
    discovery.require_plan()
    data,frozen,extra=sr.inputs(True)
    days,bars,eligible,cash,structural=data
    spy=json.loads(sr.coverage.SPY.read_bytes())["opens"]
    start=days.index("2023-01-03")
    groups=sorted(eligible[days[start]])
    tracks={k:[] for k in NAMES}
    excluded=0
    outcomes=sr.Counter()
    for i in range(start,len(days)-6,5):
        market=np.array([spy[d] for d in days[i-60:i+1]])
        market=market[1:]/market[:-1]-1
        daily={k:[] for k in NAMES}
        for g in groups:
            xs=[]
            ys=[]
            for s in eligible[days[i]][g]:
                if any(days[i-251]<d<=days[i] and posted<=days[i] and k!="ambiguous cash"
                       for d,posted,k in structural.get(s,())):
                    excluded+=1
                    continue
                xs.append(features(bars[s],days,i,market))
                y,reason=sr.outcome(s,days[i+1],days[i+6],bars,cash,structural)
                outcomes[reason]+=1
                ys.append(y)
            if len(xs)<5:
                raise ValueError("peer count")
            base,*predictors=np.asarray(xs).T
            labels=np.array(ys,dtype=float)
            if observer is not None:
                observer(days[i],g,base.copy(),predictors[0].copy(),predictors[1].copy(),labels.copy())
            for name,x in zip(NAMES,predictors):
                ordinary=sr.compare(x,base,labels)
                w=discovery.residual(x,[base])
                if abs(w@sr.unit_rank(base))>1e-9:
                    raise ValueError("residual not orthogonal")
                bound=bounded(w,labels)
                daily[name].append([*ordinary[0],ordinary[1,1],ordinary[2,1],*bound])
        for k in NAMES:
            tracks[k].append(daily[k])
    studies={}
    for name,rows in tracks.items():
        a=np.array(rows)
        path=a.mean(1)
        ic,delta,low,high,rlo,rhi=path.mean(0).tolist()
        omitted=[float(np.delete(a,j,axis=1)[:,:,4].mean()) for j in range(len(groups))]
        studies[name]=dict(available_ic=ic,available_gain=delta,paired_bounds=[low,high],
                           residual_bounds=[rlo,rhi],lower_screen=discovery.screen(path[:,4],4),
                           leave_one_sector_lower=[min(omitted),max(omitted)])
    return dict(plan=discovery.PLAN,primary_dates=len(path),prior_exclusions=excluded,
                source=frozen["input_digest"],outcomes=dict(outcomes),studies=studies,**extra)
