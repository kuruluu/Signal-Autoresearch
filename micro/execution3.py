"""Selected interaction diagnostics, no model fitting on evaluation outcomes."""
import json
from pathlib import Path
import numpy as np
import activity_queue as q
import direction_transfer
import etf_transfer
import ledger
from turnover_control import refresh

HERE=Path(__file__).resolve().parent


def influence(trial,control,k):
    a,b=np.array(trial),np.array(control)
    if a.shape!=b.shape or not 0<k<len(a):
        raise ValueError("paired path or block")
    def remaining(x):
        out=x.sum()-np.convolve(x,np.ones(k),mode="valid")
        return np.expm1(out*252/(5*(len(x)-k)))
    changes=remaining(a)-remaining(b)
    strongest=np.convolve(a-b,np.ones(k),mode="valid").argmax()
    return dict(omit_strongest=float(changes[strongest]),range=[float(changes.min()),float(changes.max())])


def repriced(book,bp):
    return book["ending"]+book["fees"]-book["turnover"]*bp/10000


def audit(cohort,data,t,inputs,check):
    x,features,y=inputs
    prior=json.loads((HERE/"interaction_transfer_result.json").read_bytes())["large_trades"][cohort]
    models=q.matrices(x,features["large_trades"],"liquidity")
    pred=[q.predictions(m,y) for m in models]
    target=y[78:]
    rank=[q.panel.corr(p,target) for p in pred]
    loss=[((p-target)**2).mean(1) for p in pred]
    mse=q.activity.describe((loss[0]-loss[1])/loss[0].mean())
    if mse!=prior["gain"]:
        raise ValueError("forecast drift")
    result=dict(mse_reduction=mse,rank_gain=q.activity.describe(rank[1]-rank[0]),tests={})
    for scenario,bp in (("original",15),("free",0),("base",5),("even",15),("odd",15),("stale",15)):
        check()
        books={}
        paths={}
        for label,p in zip(("control","trial"),pred):
            check()
            scores=-np.maximum(p,0)
            if scenario in ("even","odd"):
                scores=refresh(scores,int(scenario=="odd"))
            elif scenario=="stale":
                scores=scores[np.maximum(0,np.arange(len(scores))-1)]
            paths[label]=[]
            b=q.translation.simulate(data,t[78:],scores,"buffered",bp,returns=paths[label],
                                      model=cohort+"-"+scenario+"-"+label)
            np.testing.assert_allclose(10000*np.exp(sum(paths[label])),b["ending"],atol=1e-7,rtol=0)
            if scenario=="original" and b!=prior["books"][label]:
                raise ValueError("portfolio drift")
            books[label]=b
        a,b=books["trial"],books["control"]
        pa,pb=paths["trial"],paths["control"]
        row=dict(books=books,gap=a["cagr"]-b["cagr"],interval=q.translation.interval(pa,pb),
                 halves=[u-v for u,v in zip(a["halves"],b["halves"])],
                 ending_gap=a["ending"]-b["ending"])
        if scenario=="original":
            row.update(single=influence(pa,pb,1),block=influence(pa,pb,8))
        if scenario in ("free","base","original"):
            orig=prior["books"]
            fixed=repriced(orig["trial"],bp)-repriced(orig["control"],bp)
            row.update(fixed_gap=fixed,path_effect=row["ending_gap"]-fixed)
        result["tests"][scenario]=row
    rows=result["tests"]
    result["fragile"]=bool(min(*[rows[k]["gap"] for k in ("free","base","even","odd")],
        *rows["original"]["halves"],rows["original"]["block"]["range"][0])<=0)
    return result


def run(check):
    check()
    t,y,x,f=q.wave.matrices(check)
    sector=audit("sector",q.panel.panel(),t,(x,f,abs(y)),check)
    check()
    data,u,labels=direction_transfer.cohort()
    transfer=etf_transfer.inputs()
    np.testing.assert_allclose(transfer[2],abs(labels),atol=1e-12,rtol=0)
    style=audit("style",data,u,transfer,check)
    check()
    return dict(sector=sector,style=style,promotion=False)


if __name__=="__main__":
    x=np.zeros(170)
    x[51]=.10
    for k in (1,8):
        assert influence(x,x*0,k)["omit_strongest"]==0
        assert influence(x,x,k)["range"]==[0.,0.]
    with ledger.capture("execution3"):
        r=run(q.translation.idle_check())
    path=HERE/"execution3_result.json"
    if path.exists() and json.loads(path.read_bytes())!=r:
        raise ValueError("replay drift")
    path.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    for name in ("sector","style"):
        a=r[name]
        print(name,a["fragile"],a["rank_gain"])
        print([(k,round(v["gap"]*100,4)) for k,v in a["tests"].items()])
        v=a["tests"]["original"]
        print(v["halves"],v["interval"],v["single"],v["block"])
