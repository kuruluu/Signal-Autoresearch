"""Offline checks and exact replay for the quote study."""
import liquidity as liq
import numpy as np
import json
from unittest.mock import patch
from quote_source import params,select,retrieve


def fixtures():
    assert params("2022-01-03")["end"]=="2022-01-03T14:35:00Z"
    a=params("2023-06-09")
    assert a["end"]=="2023-06-09T13:35:00Z"
    try:
        params("2024-01-02")
    except ValueError:
        pass
    else:
        raise AssertionError("sealed date")
    q={"t":"2023-06-09T13:34:58.123456789Z","ap":100.01,"bp":99.99,"bs":1,"as":2}
    status,selected=select([q],a)
    assert status=="ok" and selected["age_ns"]==1876543211 and abs(selected["cost"]-1)<1e-10
    assert select([dict(q,t="2023-06-09T13:34:54Z")],a)[0]=="stale"
    assert select([q,dict(q,bp=101)],a)[0]=="locked_crossed"
    assert select([q,dict(q,bs=0)],a)[0]=="invalid"
    assert select([dict(q,t=a["end"])],a)[0]=="missing"
    class Client:
        def request(self,path,args,data):
            if "page_token" in args:
                return {"quotes":{"XLB":[dict(q,bp=101)]}}
            return {"quotes":{"XLB":[q]},"next_page_token":"second"}
    with patch("quote_source.time.sleep"):
        assert select(retrieve(Client(),a)["XLB"],a)[0]=="locked_crossed"


def controls():
    counts=[0,0]
    for i in range(100):
        rng=np.random.default_rng(93501+i)
        x=rng.normal(size=(100,9,2))
        noise=.12*rng.normal(size=(100,9))
        for j,mult in enumerate((0.,.35)):
            y=np.exp(noise+mult*x[:,:,1])
            pred=liq.predictions(y,x)
            counts[j]+=int(liq.assess(y,pred)["passes"])
            if i==0:
                np.testing.assert_allclose(pred,liq.independent(y.tolist(),x.tolist()),atol=1e-10)
                y[48:]*=4
                np.testing.assert_equal(pred[:17],liq.predictions(y,x)[:17])
    print("100 null and 100 volume-driven screens passed",counts)


if __name__=="__main__":
    fixtures()
    controls()
    r=liq.run()
    assert r==liq.run()
    path=liq.HERE/"liquidity_result.json"
    if path.exists():
        assert json.loads(path.read_text())==r
    else:
        path.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print({k:v for k,v in r.items() if k!="leave_one_out"})
