"""Price-level sensitivity of frozen stock alerts."""
import json
import math
import numpy as np
import range_alert as ra
tr=ra.ac.tr


def design(names,bars,days,i):
    price=np.asarray([bars[s][days[i]]["c"] for s in names],float)
    assert np.isfinite(price).all() and price.min()>0
    raw=np.column_stack([np.log(price),100/price])
    z=raw-raw.mean(0)
    for j,f in enumerate((math.log,lambda p:.01/p*10000)):
        v=list(map(f,price))
        np.testing.assert_allclose(z[:,j],np.array(v)-math.fsum(v)/len(v),atol=1e-12)
    return np.column_stack([z,ra.feature(names,bars,days,i)])


def fit(a,b):
    assert a.shape[1]==11
    cols={"base":[*range(7),8,9],"count":[*range(7),8,9,10]}
    coef={}
    for key,idx in cols.items():
        x=a[:,idx]
        q,r=np.linalg.qr(x,mode="reduced")
        coef[key]=np.linalg.solve(r,q.T@b)
        np.testing.assert_allclose(coef[key],np.linalg.lstsq(x,b,rcond=None)[0],atol=1e-10,rtol=0)
    return cols,coef


def run(check):
    check()
    x=np.random.default_rng(883).normal(size=(500,11))
    x[:,0]=1
    x[:,10]+=x[:,8]
    for k in (0,1):
        _,b=fit(x,x[:,8]+x[:,9]+k*x[:,10])
        assert abs(b["count"][-1]-k)<1e-10
    assert ra.run(check)==json.loads((tr.HERE/"range_alert_result.json").read_bytes())
    result=ra.run(check,design=design,adjusted_fit=fit)
    for key in ("development","q4","lag"):
        rates=result[key]["rates"]
        for j in (1,2):
            np.testing.assert_allclose(rates[j+3],np.subtract(rates[3],rates[j]),atol=1e-12)
    return result


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"range_price_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
