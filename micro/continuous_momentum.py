"""Fixed ETF momentum-continuity interaction, exploratory."""
import json
import math
import numpy as np
import direction_transfer as dt
import panel
import translation as tr


def unit(x):
    x=x-x.mean()
    n=np.linalg.norm(x)
    return x/n if n>1e-10 else np.zeros_like(x)


def rank(x):
    return unit(np.sign(x[:,None]-x).sum(1))


def features(path):
    m=np.prod(1+path,axis=0)-1
    c=np.sign(m)*np.sign(path).sum(0)/len(path)
    return m,c,path.std(0)


def signal(path):
    m,c,v=map(rank,features(path))
    x=np.column_stack([np.ones(len(m)),m,c,v])
    raw=m*c
    residual=unit(raw-x@np.linalg.lstsq(x,raw,rcond=None)[0])
    assert np.max(abs(x.T@residual))<1e-8
    return m,residual


def controls():
    a=np.array([[.01,.0201],[.01,0.]])
    m,c,_=features(a)
    assert abs(m[0]-m[1])<1e-12 and c.tolist()==[1.,.5]
    rng=np.random.default_rng(875)
    hits=[]
    for _ in range(300):
        _,r=signal(rng.normal(0,.01,(231,9)))
        hits.append([r@rank(rng.normal(size=9)),r@rank(r)])
    null,positive=np.mean(hits,axis=0)
    assert abs(null)<.08 and positive>.8


def assess(v,clean,ix):
    g=[float(v[k].mean()) for k in [np.arange(len(v)),*np.array_split(np.arange(len(v)),2),clean]]
    p=min(1.,float(4*(1+(v[ix].mean(1)>=2*g[0]).sum())/5001))
    return dict(mean=g[0],halves=g[1:3],ex2020=g[3],adjusted_p=p,
                passes=g[0]>=.02 and min(g)>0 and p<=.05)


def run(check):
    check()
    controls()
    result={}
    style=dt.cohort()[0]
    for key,data in (("sector",panel.panel()),("style",style)):
        check()
        _,days,o,_,_,_,div,_=data
        assert not panel.audit(data)["exclusions"]
        t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-6,5)
        assert len(t)==251 and t[0]>=252 and days[-1]<"2024"
        assert [days[i] for i in t]==style[1][252:-6:5]
        clean=np.array([all(d[:4]!="2020" for d in days[i:i+7]) for i in t])
        y=panel.labels(o,div,t,5)
        r=(o[1:]+np.diff(div,axis=0))/o[:-1]-1
        rows=[]
        for i,target in zip(t,y):
            path=r[i-252:i-21]
            assert len(path)==231
            m,c,_=features(path)
            for j in range(9):
                ratios=[(o[k,j]+(div[k,j]-div[k-1,j]))/o[k-1,j] for k in range(i-251,i-20)]
                assert abs(math.prod(ratios)-1-m[j])<1e-10
                count=sum(int(g>1)-int(g<1) for g in ratios)
                assert abs(np.sign(m[j])*count/231-c[j])<1e-10
            mom,res=signal(path)
            label=rank(target)
            base=mom@label
            rows.append((res@label,rank(mom+res)@label-base,base,np.linalg.norm(res)))
        a,b,base,norm=np.array(rows).T
        ix=((np.random.default_rng(874).integers(251,size=(5000,32,1))+np.arange(8))%251).reshape(5000,-1)[:,:251]
        result[key]=dict(momentum=float(base.mean()),degenerate=int((norm<.5).sum()),
                         residual=assess(a,clean,ix),increment=assess(b,clean,ix))
    check()
    return result


if __name__=="__main__":
    report=run(tr.idle_check())
    path=tr.HERE/"continuous_momentum_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
