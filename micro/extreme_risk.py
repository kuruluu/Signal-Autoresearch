"""Test incremental stock risk using the MAX experiment's observation grid."""
import json
import itertools
import numpy as np
import maximum_return as m


def interval(w,y):
    valid=np.isfinite(y)
    if np.ptp(y[valid])==0:
        return np.zeros(2) if valid.all() else np.array([-1.,1.])
    return m.bounds(w,y)


def scores(prices):
    r=prices[:,1:]/prices[:,:-1]-1
    x=np.column_stack([np.ones(len(r)),m.rank(r.std(1)),
        m.rank((np.minimum(r,0)**2).mean(1)),m.rank(prices[:,-1]/prices[:,0]-1),
        m.rank(abs(prices[:,-1]/prices[:,-6]-1))])
    for key,v in (("max",r.max(1)),("neg_min",-r.min(1))):
        raw=m.rank(v)
        z=m.unit(raw-x@np.linalg.lstsq(x,raw,rcond=None)[0])
        assert max(abs(x.T@z))<1e-8
        yield key,(raw,z)


def controls():
    rng=np.random.default_rng(880)
    prices=np.exp(rng.normal(0,.015,(120,22)).cumsum(1))
    for _,(_,z) in scores(prices):
        assert interval(z,z)[0]>.85
        assert abs(z@m.rank(rng.normal(size=len(z))))<.3
    w=m.rank(np.array([4,2,3,5,0,1]))
    lo,hi=interval(w,np.array([0.,0.,1.,2.,np.nan,np.nan]))
    for a,b in itertools.product([0.,.5,1.,1.5,2.,3.],repeat=2):
        assert lo-1e-10<=w@m.rank(np.array([0.,0.,1.,2.,a,b]))<=hi+1e-10
    assert interval(w,np.zeros(6)).tolist()==[0,0]
    assert interval(w,np.r_[np.zeros(5),np.nan]).tolist()==[-1,1]


def run(check):
    check()
    controls()
    old,new,full,_=m.vintage.load(check)
    parent=json.loads((m.tr.HERE/"maximum_return_result.json").read_bytes())
    out={}
    for label,data,previous in (("development",new,old[3]),("q4",full,None)):
        rows={}
        maturity={}
        def observe(day,group,prices,labels,mature):
            cells=rows.setdefault(day,{})
            assert group not in cells
            cell=cells[group]={}
            maturity[day]=mature
            for name,weights in scores(prices):
                for target,y in (("absolute",abs(labels)),("loss",np.maximum(-labels,0))):
                    cell[name+"_"+target]=[[interval(w,v) for w in weights] for v in y.T]
        if m.study(data,previous,check,observe)!=parent[label]:
            raise ValueError("parent drift")
        dates=sorted(rows)
        groups=sorted(rows[dates[0]])
        assert len(groups)==11 and len(dates)==(37 if previous else 12)
        for key in rows[dates[0]][groups[0]]:
            a=np.array([[rows[d][g][key] for g in groups] for d in dates])
            r=m.summarize(a[:,:,0,1],5,previous is not None)
            r["raw_bounds"]=a[:,:,0,0].mean((0,1)).tolist()
            if previous:
                r["original"]=a[:,:,1,1].mean((0,1)).tolist()
            else:
                mask=np.array([maturity[d] for d in dates])
                assert mask.sum()==8
                r["lag"]=a[mask,:,0,1].mean((0,1)).tolist()
            out.setdefault(key,{})[label]=r
    for r in out.values():
        r["screen"]=r["development"]["passes"] and min(r["q4"]["bounds"][0],r["q4"]["lag"][0])>0
    check()
    return out


if __name__=="__main__":
    report=run(m.tr.idle_check())
    path=m.tr.HERE/"extreme_risk_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for key,v in report.items():
        d,q=v["development"],v["q4"]
        print(key,d["raw_bounds"],d["bounds"],d["adjusted_p"],q["bounds"],q["lag"],v["screen"])
