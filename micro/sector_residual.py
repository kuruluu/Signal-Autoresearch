"""Chronological sector-relative forecast after removing SPY exposure."""
import json
import numpy as np
import translation as tr
import panel


def rank(x):
    return .5*np.sign(x[:,None]-x).mean(1)


def score(r,m):
    z=m-m.mean()
    beta=z@r/(z@z)
    e=r-m[:,None]*beta
    assert e.std(0).min()>0
    X=np.column_stack((np.ones(len(m)),m))
    ref=np.linalg.lstsq(X,r,rcond=None)[0]
    value=e.sum(0)/e.std(0)
    np.testing.assert_allclose(value,len(m)*ref[0]/(r-X@ref).std(0),atol=1e-9,rtol=1e-10)
    return value


def inputs(r,m,i):
    past=r[i-147:i-21]
    assert past.shape==(126,9)
    return np.column_stack([rank(x) for x in (past.sum(0),past.std(0),
        r[i-21:i].sum(0),score(past,m[i-147:i-21]))])


def controls():
    rng=np.random.default_rng(901)
    r=rng.normal(size=(210,9))
    m=rng.normal(size=210)
    np.testing.assert_allclose(score(r+m[:,None]*np.arange(9),m),score(r,m),atol=1e-9)
    assert np.all(score(r+.3,m)>score(r,m))
    x=inputs(r,m,160)
    r[160:]=100
    m[160:]=-100
    np.testing.assert_array_equal(x,inputs(r,m,160))


def run(check):
    check()
    controls()
    data=panel.panel()
    _,days,o,_,_,_,cash,spy=data
    assert not panel.audit(data)["exclusions"] and days[-1]=="2023-12-29"
    price=np.array([spy["opens"][d] for d in days])
    div=np.array([spy["dividends"].get(d,0.) for d in days])
    m=(price[1:]+div[1:])/price[:-1]-1
    r=(o[1:]+np.diff(cash,axis=0))/o[:-1]-1
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    assert len(t)==248 and t.min()>=147
    x=np.array([inputs(r,m,i) for i in t])
    y=panel.labels(o,cash,t,5)
    target=np.array([rank(row) for row in y])
    forecasts=[]
    coefs=[]
    for j in range(78,len(t)):
        if j%40==0:
            check()
        keep=t+6<t[j]
        assert t[keep][-1]+6<t[j]<=t[~keep][0]+6
        a=x[keep].reshape(-1,4)
        b=target[keep].ravel()
        pred=[]
        for k in (3,4):
            beta=np.linalg.lstsq(a[:,:k],b,rcond=None)[0]
            pred.append(x[j,:,:k]@beta)
        forecasts.append(pred)
        coefs.append(beta[-1])
    base,full=[panel.corr(p,y[78:]) for p in np.array(forecasts).transpose(1,0,2)]
    d=full-base
    ix=((np.random.default_rng(901).integers(170,size=(5000,22,1))+np.arange(8))%170).reshape(5000,-1)[:,:170]
    p=float((1+(d[ix].mean(1)>=2*d.mean()).sum())/5001)
    halves=[float(a.mean()) for a in np.array_split(d,2)]
    ex=float(d[[not days[i].startswith("2020") for i in t[78:]]].mean())
    beta=float(np.median(coefs))
    check()
    return dict(n=len(d),first=days[t[78]],last=days[t[-1]],base=float(base.mean()),full=float(full.mean()),
                gain=float(d.mean()),halves=halves,excluding_2020=ex,median_beta=beta,p=p,
                passes=bool(d.mean()>=.02 and min(halves+[ex,beta,full.mean()])>0 and p<=.05))


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"sector_residual_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
