"""Prior-session transaction counts and ETF quoted half-spreads."""
import json
import numpy as np
import liquidity as l
import translation as tr


def predict(y,x):
    out=[]
    med=np.array([np.median(y[i-12:i],0) for i in range(12,len(y))])
    for i in range(32,len(y)):
        a=x[12:i].reshape(-1,x.shape[-1])
        mu,sd=a.mean(0),a.std(0)
        assert sd.min()>0
        z=(a-mu)/sd
        target=np.log(y[12:i]/med[:i-12]).ravel()
        w=np.linalg.lstsq(np.vstack([z,5*np.eye(len(mu))]),
                          np.r_[target,np.zeros(len(mu))],rcond=None)[0]
        out.append(med[i-12]*np.clip(np.exp(((x[i]-mu)/sd)@w),.5,2))
    return np.array(out)


def run(check):
    check()
    rng=np.random.default_rng(894)
    a=rng.normal(size=(97,9,3))
    np.testing.assert_allclose(predict(np.ones((97,9)),a),1)
    b=np.exp(.2*a[:,:,2])
    assert np.abs(predict(b,a)-b[32:]).mean()<np.abs(predict(b,a[:,:,:2])-b[32:]).mean()/2
    dates,y,x,coverage=l.data()
    assert coverage==json.loads((tr.HERE/"liquidity_result.json").read_bytes())["coverage"]
    check()
    p,days,*_=l.panel.panel()
    bars=p.load(l.panel.DATA/"p06_sector_feasibility_bars.json",l.panel.BARS)
    n=[]
    for s in p.SYMBOLS:
        rows=bars[s][-len(days):]
        assert [r["t"][:10] for r in rows]==days
        n.append([r["n"] for r in rows])
    n=np.array(n,float).T
    ix=[days.index(d)-1 for d in dates]
    assert min(ix)>=20 and n.min()>0
    surprise=np.log(n[ix]/np.array([n[i-20:i].mean(0) for i in ix]))
    old=l.predictions(y,x)
    np.testing.assert_allclose(predict(y,x),old[:,:,2],atol=1e-12,rtol=0)
    new=predict(y,np.dstack([x,surprise]))
    loss=np.abs(new-y[32:]).mean(1)
    gain=np.abs(old[:,:,[0,2]]-y[32:,:,None]).mean(1)-loss[:,None]
    m=len(gain)
    idx=((np.random.default_rng(894).integers(m,size=(5000,(m+3)//4,1))+np.arange(4))%m).reshape(5000,-1)[:,:m]
    lower=np.quantile(gain[idx].mean(1),.025,axis=0)
    halves=np.array([v.mean(0) for v in np.array_split(gain,2)])
    check()
    return dict(dates=m,comparators=["median","volume_model"],mae_bp=float(loss.mean()),
                reduction_bp=gain.mean(0).tolist(),lower=lower.tolist(),halves=halves.tolist(),
                passes=bool(gain.mean(0).min()>=.01 and lower.min()>0 and halves.min()>0))


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"count_quotes_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
