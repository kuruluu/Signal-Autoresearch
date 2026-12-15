"""Liquid stock MAX transfer with immutable historical cash sensitivity."""
import json
from collections import Counter
import numpy as np
import stock_vintage as vintage
import stock_reversal as sr
from stock_pair import bounds
from continuous_momentum import rank,unit,tr


def scores(prices):
    r=prices[:,1:]/prices[:,:-1]-1
    raw=rank(-r.max(1))
    x=np.column_stack([np.ones(len(r)),rank(r.std(1)),rank(prices[:,-1]/prices[:,0]-1)])
    residual=unit(raw-x@np.linalg.lstsq(x,raw,rcond=None)[0])
    assert np.max(abs(x.T@residual))<1e-8
    return raw,residual


def controls():
    np.testing.assert_allclose(rank(np.array([0.,1.,1.,2.])),[-2**-.5,0,0,2**-.5])
    rng=np.random.default_rng(879)
    prices=np.exp(rng.normal(0,.02,(100,22)).cumsum(1))
    raw,res=scores(prices)
    target=np.array([-max(b/a-1 for a,b in zip(p,p[1:])) for p in prices])
    assert raw@rank(target)>.999 and res@rank(target)>.2
    assert np.linalg.norm(scores(np.ones((8,22)))[1])==0


def summarize(a,h,primary):
    n=len(a)
    path=a.mean(1)
    v=path[:,0]
    result=dict(dates=n,bounds=path.mean(0).tolist())
    if primary:
        block=4 if h==5 else 8
        starts=np.random.default_rng(878).integers(n,size=(5000,(n+block-1)//block,1))
        ix=((starts+np.arange(block))%n).reshape(5000,-1)[:,:n]
        p=min(1.,float(4*(1+(v[ix].mean(1)>=2*v.mean()).sum())/5001))
        halves=[float(z.mean()) for z in np.array_split(v,2)]
        worst=min(float(np.delete(a,j,axis=1)[:,:,0].mean()) for j in range(11))
        result.update(halves=halves,worst=worst,adjusted_p=p,
                      passes=bool(v.mean()>=.02 and min(halves+[worst])>0 and p<=.05))
    return result


def study(data,previous,check,observer=None):
    days,bars,eligible,cash,events=data
    primary=previous is not None
    start=days.index("2023-01-03" if primary else "2023-10-02")
    groups=sorted(eligible[days[start]])
    assert len(groups)==11
    tracks={5:[],20:[]}
    outcomes={h:Counter() for h in tracks}
    mature={h:[] for h in tracks}
    for i in range(start,len(days)-6,5):
        if (i-start)%20==0:
            check()
        day=days[i]
        horizons=[h for h in tracks if i+h+1<len(days)]
        cells={h:[] for h in horizons}
        for g in groups:
            names=[s for s in eligible[day][g] if not any(
                days[i-21]<d<=day and posted<=day for d,posted,_ in events.get(s,()))]
            assert len(names)>=5
            prices=np.array([[bars[s][d]["c"] for d in days[i-21:i+1]] for s in names],float)
            weights=scores(prices)
            scalar=np.array([-max(b/a-1 for a,b in zip(p,p[1:])) for p in prices])
            np.testing.assert_allclose(weights[0],sr.unit_rank(scalar),atol=1e-10)
            for h in horizons:
                a,b=days[i+1],days[i+1+h]
                labels=[]
                for s in names:
                    y,reason=sr.outcome(s,a,b,bars,cash,events)
                    outcomes[h][reason]+=1
                    old=sr.outcome(s,a,b,bars,previous,events)[0] if primary else y
                    assert (old is None)==(y is None)
                    if old!=y:
                        outcomes[h]["revised"]+=1
                    labels.append([y,old])
                y=np.asarray(labels,float)
                assert np.isfinite(y[:,0]).sum()>=3
                if observer is not None and h==5:
                    observer(day,g,prices.copy(),y.copy(),vintage.mature(b,days[-1]))
                cells[h].append([[bounds(w,v) for w in weights] for v in y.T])
        for h in horizons:
            tracks[h].append(cells[h])
            mature[h].append(vintage.mature(days[i+h+1],days[-1]))
    out={}
    for h,rows in tracks.items():
        x=np.array(rows)
        assert len(rows)==({5:37,20:34} if primary else {5:12,20:9})[h]
        report=dict(outcomes=dict(outcomes[h]))
        for j,key in enumerate(("raw","residual")):
            r=summarize(x[:,:,0,j],h,primary)
            sensitivity=x[:,:,1,j] if primary else x[mature[h],:,0,j]
            r["original" if primary else "lag"]=summarize(sensitivity,h,False)
            report[key]=r
        out[str(h)]=report
    return out


def run(check):
    check()
    controls()
    old,new,full,_=vintage.load(check)
    development=study(new,old[3],check)
    q4=study(full,None,check)
    check()
    return dict(development=development,q4=q4,promotion=False)


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"maximum_return_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
