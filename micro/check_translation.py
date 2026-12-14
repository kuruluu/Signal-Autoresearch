"""Compare frozen outcomes, allocation behavior and independent accounting controls."""
import json
import numpy as np
import translation as t

def run():
    saved=json.loads((t.HERE/"translation_result.json").read_bytes())
    fresh=json.loads((t.HERE/"state/TRANSLATION.json").read_bytes())
    assert fresh==saved
    for name,m in saved["studies"].items():
        assert m["forward_review"]==all(t.decision(m["full"],saved["control"]).values())
        np.testing.assert_allclose(sum(m[k] for k in ("ideal_gap","sizing_and_rounding","settlement",
            "preopen_limits","friction")),m["net_gap"],atol=1e-12)
        assert not m["promotion"]
    row=np.arange(9.)
    np.testing.assert_allclose(t.weights(row,"buffered",None),np.arange(1,10)/45)
    np.testing.assert_allclose(t.weights(row*0,"rank",None),np.full(9,1/9))
    close=np.full(9,100.)
    held=np.zeros(9,dtype=int)
    shares=t.research_target("high",row,close,held,10000,initial=True)
    assert shares.tolist()==[2,4,6,8,11,13,15,17,20]
    shares[8]-=1
    assert t.research_target("intermediate12",row,close,shares,10000)[8]==19
    try:
        t.research_target("day_reversal",row,close,held,10000,initial=True)
    except ValueError:
        pass
    else:
        raise AssertionError("withheld feature accepted")
    dates=list(range(20))
    bars=np.ones((20,9))*100
    data=(None,dates,bars,bars,{},None,None,None)
    for p in t.POLICIES:
        book=t.simulate(data,np.array([0,5]),np.stack([row,-row]),p,15)
        np.testing.assert_allclose(book["ending"],10000-book["fees"])
        assert abs(np.prod(1+np.asarray(book["halves"]))**.5-1-book["cagr"])<1e-10
    print("Exact historical replay, attribution, ties, buffer, exclusions and flat-price cash accounting passed.")

if __name__=="__main__":
    run()
