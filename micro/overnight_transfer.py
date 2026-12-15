"""Daily SPY contrasts. The same-close endpoint is descriptive only."""
import json
from pathlib import Path
import numpy as np
import overnight_source as src
import engine
import translation

PIN="25e8178fe48010abd24fef2a5d6b41cbd8d026c2d9e098473d3c9b49d3ffda1e"
NAMES=("already_closed","next_session","following_gap","five_sessions")


def observations():
    rows,h=src.load()
    raw=engine.SOURCE.read_bytes()
    if src.digest(raw)!=engine.DIGEST or h!=PIN:
        raise ValueError("data drift")
    spy=json.loads(raw)
    days=[r["t"][:10] for r in rows]
    if days!=sorted(d for d in spy["opens"] if d>="2017") or days[-1]>"2023-12-29":
        raise ValueError("wrong dates")
    o,c=np.array([[r["o"],r["c"]] for r in rows],float).T
    np.testing.assert_array_equal(o,[spy["opens"][d] for d in days])
    if not np.isfinite([o,c]).all() or min(o.min(),c.min())<=0:
        raise ValueError("invalid price")
    cash=np.array([spy["dividends"].get(d,0.) for d in days])
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-6)
    entry=np.stack((c[t],o[t+1],c[t+1],o[t+1]),axis=1)
    exit=np.stack((o[t+1],c[t+1],o[t+2],o[t+6]),axis=1)
    div=np.stack((cash[t+1],np.zeros(len(t)),cash[t+2],
                  cash.cumsum()[t+6]-cash.cumsum()[t+1]),axis=1)
    total=(exit+div)/entry-1
    net=(exit*.9985+div)/(entry*1.0015)-1
    for i,j in enumerate(t):
        assert abs(total[i,3]-(o[j+6]+sum(cash[j+2:j+7]))/o[j+1]+1)<1e-12
    # Integer cents are not assumed. Use a rounding tolerance for threshold ties.
    move=np.round(c[t]/o[t]-1,12)
    return np.array(days)[t],move,total,net,div/entry


def contrast(groups,values):
    return values[groups==-1].mean(0)-values[groups==1].mean(0)


def bootstrap(groups,y,check):
    n=len(groups)
    rng=np.random.default_rng(711)
    draws=[]
    for i in range(100):
        if i%20==0:
            check()
        idx=((rng.integers(n,size=(50,(n+19)//20,1))+np.arange(20))%n).reshape(50,-1)[:,:n]
        sums=[]
        for sign in (-1,1):
            mask=groups[idx]==sign
            if not mask.any(1).all():
                raise ValueError("empty resampled group")
            sums.append(np.einsum("ij,ijk->ik",mask,y[idx])/mask.sum(1)[:,None])
        draws.extend(sums[0]-sums[1])
    return np.array(draws)


def run(check):
    check()
    dates,move,y,net,div=observations()
    groups=(move>=.01).astype(int)-(move<=-.01).astype(int)
    parts=np.array_split(np.arange(len(groups)),2)
    counts=[[int((groups[ix]==k).sum()) for k in (-1,1)] for ix in parts]
    if min(np.ravel(counts))<10 or min(np.sum(counts,0))<30:
        raise ValueError("coverage")
    delta=contrast(groups,y)
    halves=np.array([contrast(groups[ix],y[ix]) for ix in parts])
    keep=~np.char.startswith(dates,"2020")
    # Remove decisions whose longest outcome also reaches into 2020.
    keep[:-6]&=keep[6:].copy()
    sensitivity=contrast(groups[keep],y[keep])
    draws=bootstrap(groups,y,check)
    p=np.minimum(1.,4*(1+(draws>=2*delta).sum(0))/5001)
    result={}
    for j,name in enumerate(NAMES):
        result[name]=dict(selloff=float(y[groups==-1,j].mean()),rally=float(y[groups==1,j].mean()),
            gap=float(delta[j]),cash_gap=float(contrast(groups,div)[j]),halves=halves[:,j].tolist(),
            excluding_2020=float(sensitivity[j]),ci=np.quantile(draws[:,j],[.025,.975]).tolist(),
            adjusted_p=float(p[j]),passes=bool(p[j]<=.05 and min(halves[:,j])>0 and delta[j]>0),
            selloff_net=float(net[groups==-1,j].mean()) if j else None)
    check()
    return dict(source=PIN,first=str(dates[0]),last=str(dates[-1]),dates=len(dates),
                selloff_rally_by_half=counts,tests=result,promotion=False)


if __name__=="__main__":
    check=translation.idle_check()
    check()
    toy=np.tile([-1,1,0],50)
    fixture=np.column_stack((-toy,toy,np.zeros(len(toy))))
    np.testing.assert_allclose(bootstrap(toy,fixture,check),np.tile([2,-2,0],(5000,1)))
    result=run(check)
    dest=Path(__file__).with_name("overnight_transfer_result.json")
    if dest.exists() and result!=json.loads(dest.read_bytes()):
        raise ValueError("replay drift")
    dest.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
