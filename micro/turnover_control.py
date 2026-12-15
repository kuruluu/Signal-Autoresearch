"""Frozen ten-session refresh sensitivity on both phase offsets."""
import json
import numpy as np
import activity_queue as q
import ledger

HERE=q.wave.HERE


def refresh(scores,phase):
    if phase not in (0,1):
        raise ValueError("invalid offset")
    i=np.arange(len(scores))
    return scores[np.maximum(0,i-(i-phase)%2)]


def run(check):
    t,y,base,features=q.wave.matrices(check)
    data=q.panel.panel()
    prior=json.loads((HERE/"breadth_audit_result.json").read_bytes())["books"]
    result={}
    for bp in (15,5,0):
        books={}
        paths={}
        for model,m in (("control",base),("trial",np.dstack((base,features["breadth"])))):
            check()
            scores=-np.maximum(0,q.predictions(m,abs(y)))
            for suffix,active in (("",scores),("_even",refresh(scores,0)),("_odd",refresh(scores,1))):
                check()
                name=model+suffix
                paths[name]=[]
                r=q.translation.simulate(data,t[78:],active,"buffered",bp,model=name,returns=paths[name])
                if not suffix and bp!=5:
                    old=prior[name+str(bp)]
                    if any(old[k]!=v for k,v in r.items()):
                        raise ValueError("replay drift")
                np.testing.assert_allclose(np.expm1(np.mean(paths[name])*252/5),r["cagr"],atol=1e-12)
                books[name]=r
        contrasts={}
        for a,b in (("control_even","control"),("control_odd","control"),
                    ("trial_even","trial"),("trial_odd","trial"),
                    ("trial_even","control_even"),("trial_odd","control_odd"),("trial","control")):
            check()
            x,z=books[a],books[b]
            contrasts[a+"-vs-"+b]=dict(gap=x["cagr"]-z["cagr"],
                interval=q.translation.interval(paths[a],paths[b]),
                halves=[i-j for i,j in zip(x["halves"],z["halves"])],
                turnover_reduction=1-x["turnover"]/z["turnover"],
                drawdown_change=x["drawdown"]-z["drawdown"],idle_change=x["idle"]-z["idle"])
        result[str(bp)]=dict(books=books,comparisons=contrasts)
    check()
    return result


if __name__=="__main__":
    x=np.arange(6)
    assert refresh(x,0).tolist()==[0,0,2,2,4,4]
    assert refresh(x,1).tolist()==[0,1,1,3,3,5]
    with ledger.capture("turnover-control"):
        r=run(q.translation.idle_check())
    path=HERE/"turnover_control_result.json"
    if path.exists() and json.loads(path.read_bytes())!=r:
        raise ValueError("result drift")
    path.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for k,v in r["15"]["comparisons"].items():
        print(k,v)
