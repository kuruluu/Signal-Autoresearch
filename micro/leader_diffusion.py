"""Cross-sector delayed response with conservative missing-label bounds."""
import json
from collections import Counter
from itertools import combinations
import numpy as np
import stock_reversal as sr
import translation as tr


def interval(y):
    v=np.asarray(y,float)
    assert np.isfinite(v).sum()>len(v)/2
    return np.array([np.median(np.where(np.isnan(v),z,v)) for z in (-np.inf,np.inf)])


def pair(a,b):
    x,y,u,v=a
    X,Y,U,V=b
    m,n=np.sign(x-X),np.sign(y-Y)
    def spread(l,r):
        return np.sign(l-r[::-1])
    f=spread(v,V)
    first=np.sort(m*f)
    reverse=np.sort(n*spread(u,U))
    return np.array([first,np.sort((m-n)*f),first-reverse[::-1]])


def controls():
    assert np.array_equal(interval([0,1,2,3,None]),[1,2])
    def point(x):
        return np.array([x,x])
    a=(1,-1,point(1),point(1))
    b=(0,0,point(0),point(0))
    np.testing.assert_array_equal(pair(a,b),[[1,1],[2,2],[2,2]])
    ambiguous=pair((1,-1,point(1),interval([-1,1,None])),b)
    for r in (-2,0,2):
        actual=pair((1,-1,point(1),interval([-1,1,r])),b)
        assert (ambiguous[:,0]<=actual[:,0]).all() and (ambiguous[:,1]>=actual[:,1]).all()


def evaluate(data,first,check,early=False):
    days,bars,eligible,cash,actions=data
    start=days.index(first)
    assert days[-1] <= "2023-12-29"
    groups=sorted(eligible[days[start]])
    pairs=list(combinations(range(len(groups)),2))
    assert len(pairs)==55
    rows=[]
    counts=Counter()
    for i in range(start,len(days)-6,5):
        if len(rows)%6==0:
            check()
        if early:
            from datetime import date
            if (date.fromisoformat(days[-1])-date.fromisoformat(days[i+6])).days<30:
                break
        cells=[]
        for group in groups:
            members=[]
            for s in eligible[days[i]][group]:
                if any(days[i-25]<=d<=days[i] and post<=days[i] for d,post,_ in actions.get(s,())):
                    counts["excluded"]+=1
                    continue
                adv=sum(bars[s][d]["c"]*bars[s][d]["v"] for d in days[i-25:i-5])/20
                members.append((adv,s))
            members.sort()
            k=len(members)//3
            assert k>=3 and not set(members[:k]).intersection(members[-k:])
            def collect(block):
                scores,labels=[],[]
                for _,s in block:
                    scores.append(bars[s][days[i]]["c"]/bars[s][days[i-5]]["c"]-1)
                    y,reason=sr.outcome(s,days[i+1],days[i+6],bars,cash,actions)
                    counts[reason]+=1
                    labels.append(y)
                return np.median(scores),interval(labels)
            x,u=collect(members[-k:])
            y,v=collect(members[:k])
            cells.append((x,y,u,v))
        vals=np.array([pair(cells[a],cells[b]) for a,b in pairs])
        if all(u[0]==u[1] and v[0]==v[1] for _,_,u,v in cells):
            x,y,u,v=np.array([[x,y,u[0],v[0]] for x,y,u,v in cells]).T
            def concord(a,b):
                return np.sign((a[:,None]-a)*(b[:,None]-b)).sum()/110
            r=concord(x,v)
            np.testing.assert_allclose(vals.mean(0)[:,0],[r,r-concord(y,v),r-concord(y,u)],atol=1e-12)
            counts["fully_resolved_dates"]+=1
        rows.append(vals)
    check()
    n=len(rows)
    assert (6<=n<12) if early else n==(37 if first=="2023-01-03" else 12)
    ix=((np.random.default_rng(877).integers(n,size=(5000,(n+3)//4,1))+np.arange(4))%n).reshape(5000,-1)[:,:n]
    report=dict(counts=dict(counts),dates=len(rows))
    for j,name in enumerate(("leader","vs_own","vs_reverse")):
        arr=np.array(rows)[:,:,j]
        path=arr.mean(1)
        v=path[:,0]
        p=min(1.,float(3*(1+(v[ix].mean(1)>=2*v.mean()).sum())/5001))
        halves=[float(g.mean()) for g in np.array_split(v,2)]
        worst=min(float(arr[:,[s not in pair_ids for pair_ids in pairs],0].mean()) for s in range(11))
        report[name]=dict(bounds=path.mean(0).tolist(),halves=halves,worst=worst,adjusted_p=p,
                          passes=bool(v.mean()>=.02 and min(halves+[worst])>0 and p<=.05))
    return report


if __name__=="__main__":
    import sys
    check=tr.idle_check()
    check()
    controls()
    path=tr.HERE/"leader_diffusion_result.json"
    if "--q4" in sys.argv:
        import stock_q4
        data,audit=stock_q4.extension(check)
        prior=([d for d in data[0] if d<"2023-10-02"],*data[1:])
        old_cash=sr.inputs(True)[0][3]
        assert all(data[3][s][d]==rate for s,events in old_cash.items() for d,rate in events.items())
        added=sum(d<"2023-10-02" and d not in old_cash.get(s,{}) for s,events in data[3].items() for d in events)
        assert added==audit["prior_added"]==85
        restored=(*prior[:3],old_cash,prior[4])
        assert evaluate(restored,"2023-01-03",check)==json.loads(path.read_bytes())
        report=dict(added=added,corrected=evaluate(prior,"2023-01-03",check),
                    quarter=evaluate(data,"2023-10-02",check),
                    lag_sensitivity=evaluate(data,"2023-10-02",check,True))
        path=tr.HERE/"leader_diffusion_q4_result.json"
    else:
        report=evaluate(sr.inputs(True)[0],"2023-01-03",check)
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
