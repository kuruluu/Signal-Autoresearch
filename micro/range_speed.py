"""Matched 21 versus 63 trading day alert precision and replacement."""
import json
import math
import numpy as np
import range_stability as rs
from range_risk import measure
from range_alert import bound


def compare(data,year,check,observer=None):
    days,bars=data[:2]
    previous={}
    rows={}
    turnover=[]
    removed=unknown=0
    def observe(i,sector,n,names,y):
        nonlocal removed,unknown
        removed+=n-len(names)
        x=np.array([[[bars[s][d][k] for k in ("o","h","l","c")]
                     for d in days[i-62:i+1]] for s in names],float)
        assert x.shape==(len(names),63,4)
        fast=rs.flags(names,rs.feature(names,bars,days,i))
        width=measure(x)
        slow=rs.flags(names,width)
        if observer is not None:
            observer(i,sector,tuple(names),fast>0,width,y.copy())
        for w,k in ((fast,21),(slow,63)):
            scores=[sum(math.log(h/l)**2 for _,h,l,_ in block[-k:])/k for block in x]
            selected=sorted(zip(names,scores),key=lambda item:(-item[1],item[0]))[:len(names)//5]
            assert set(np.array(names)[w>0])=={s for s,_ in selected}
        unknown+=int((~np.isfinite(y)&(fast+slow>0)).sum())
        current=[dict((s,v) for s,v in zip(names,w) if v) for w in (fast,slow)]
        if sector in previous:
            changes=[]
            for a,b in zip(previous[sector],current):
                delta=rs.turnover(a,b)
                assert abs(delta-(1-len(a.keys()&b.keys())/max(len(a),len(b))))<1e-10
                changes.append(delta)
            turnover.append(changes)
        previous[sector]=current
        rows.setdefault(i,{})[sector]=[*bound(fast,y),*bound(slow,y),*bound(fast-slow,y),
                                        np.minimum(fast,slow).sum()]
    parent=rs.evaluate(data,year,check,observe)
    assert parent==json.loads((rs.tr.HERE/"range_stability_result.json").read_bytes())[str(year)]
    a=np.array([[group[k] for k in sorted(previous)] for group in rows.values()])
    assert a.shape==(49,11,7) and len(turnover)==48*11 and list(rows)==sorted(rows)
    means=a.mean((0,1))
    assert means[4]>=means[0]-means[3]-1e-10 and means[5]<=means[1]-means[2]+1e-10
    daily=a[:,:,4].mean(1)
    halves=[float(t.mean()) for t in np.array_split(daily,2)]
    worst=min(float(np.delete(a[:,:,4],j,axis=1).mean()) for j in range(11))
    ix=((np.random.default_rng(899).integers(49,size=(5000,13,1))+np.arange(4))%49).reshape(5000,-1)[:,:49]
    p=min(1.,float(2*(1+(daily[ix].mean(1)>=2*daily.mean()).sum())/5001))
    t=np.mean(turnover,0)
    check()
    return dict(removed=removed,unknown_flagged=unknown,fast=means[:2].tolist(),
                slow=means[2:4].tolist(),difference=means[4:6].tolist(),overlap=float(means[6]),
                turnover=t.tolist(),extra_bp=[float(2*c*(t[0]-t[1])) for c in (5,15)],
                halves=halves,worst=worst,adjusted_p=p,
                passes=bool(means[4]>=.01 and min(halves+[worst])>0 and p<=.05))


if __name__=="__main__":
    check=rs.tr.idle_check()
    check()
    assert bound(np.array([0.,1.,-1.]),np.array([np.nan,.05,np.nan]))==[0.,1.]
    result={"2022":compare(rs.rp.load(check)[0],2022,check),
            "2023":compare(rs.ac.vintage.load(check)[2],2023,check)}
    path=rs.tr.HERE/"range_speed_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
