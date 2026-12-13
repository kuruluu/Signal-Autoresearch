"""Version 2. Forward selection is deliberately separate from exploratory routing."""
import hashlib
import json
from pathlib import Path
import numpy as np
import formula as f
import panel

HERE=Path(__file__).resolve().parent
PLAN="78dfb0c5cce6a4506a2d6d3c8b94a40d1354bf5135f7ca25c9598c107b3e4a11"
COMPONENTS={"strength":["skip","risk"],"liquidity":["reversal","risk"],"pressure":["reversal","volume"]}


def require_plan():
    if hashlib.sha256((HERE/"DETECTION_V2.md").read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=PLAN:
        raise ValueError("review discovery plan")


def unit(z):
    norm=np.linalg.norm(z,axis=-1,keepdims=True)
    return np.divide(z,norm,out=np.zeros_like(z,dtype=float),where=norm>1e-10)


def residual(score,controls):
    x=f.ranks(score)
    design=np.stack([f.ranks(a) for a in controls],axis=-1)
    projection=design@(np.linalg.pinv(design,rcond=1e-10)@x[...,None])
    return unit(x-projection[...,0])


def incremental(score,y,controls):
    return (residual(score,controls)*unit(f.ranks(y))).sum(-1)


def screen(values,block=8):
    z=np.asarray(values)
    if z.ndim!=1 or len(z)<2*block or not np.isfinite(z).all():
        raise ValueError("incomplete screen")
    halves=[float(h.mean()) for h in np.array_split(z,2)]
    chunks=z[:len(z)//block*block].reshape(-1,block).mean(1)
    return dict(mean=float(z.mean()),halves=halves,blocks=len(chunks),
                descriptive_se=float(chunks.std(ddof=1)/np.sqrt(len(chunks))),
                watch=bool(z.mean()>=.01 and min(halves)>0))


def etf(reg,attribution):
    require_plan()
    data=panel.panel()
    if reg["protocol"]!=panel.PROTOCOL or panel.audit(data)["exclusions"]:
        raise ValueError("design drift")
    days,o,c,inputs,div=data[1],data[2],data[3],data[5],data[6]
    clock=np.broadcast_to(np.arange(len(days))[:,None],c.shape)
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    def calc(tree):
        return f.compute(tree,inputs,dict.fromkeys(inputs,clock))[0][t]
    kind=reg["kind"]
    x=reg["sign"]*calc(reg["formula"])
    y=panel.labels(o,div,t,5)
    controls=[calc(f.expression(k)) for k in ["momentum"]+COMPONENTS.get(kind,[])]
    z=incremental(x,y,controls)
    # Independent per-date regression, explicit intercept, no outcomes used in fit.
    for i,value in enumerate(z):
        a=np.column_stack([np.ones(len(x[i]))]+[f.ranks(q[i]) for q in controls])
        b=f.ranks(x[i])
        err=b-a@np.linalg.lstsq(a,b,rcond=1e-10)[0]
        np.testing.assert_allclose(value,unit(err)@unit(f.ranks(y[i])),atol=1e-9)
    report=screen(z)
    metrics=attribution["metrics"]
    removed=metrics["without_"+kind]
    wins=sum(a>b for a,b in zip(metrics["ridge"]["folds"],removed["folds"]))
    leads=[]
    if report["watch"]:
        leads.append("residual ranking")
    if removed["ridge_minus_ic"]>=.01 and wins>=4:
        leads.append("combination IC")
    if removed["ridge_minus_cagr"]>=.01:
        leads.append("combination economics")
    return dict(kind=kind,screen=report,positive_folds=wins,incremental_ic=removed["ridge_minus_ic"],
                incremental_cagr=removed["ridge_minus_cagr"],leads=leads,plan=PLAN)


def calibrate():
    from calibration import simulate
    require_plan()
    result={}
    for mode in ("null","weak","conditional"):
        counts={}
        for name,seeds in (("original40",range(40)),("additional200",range(8000,8200))):
            scores=[]
            for seed in seeds:
                x,y,controls=simulate(mode,seed,paths=True)
                scores.append(screen(incremental(x,y,controls))["watch"])
            counts[name]=sum(scores)
        result[mode]=counts
    return result
