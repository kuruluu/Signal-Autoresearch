"""Synchronized block bootstrap across the registered family of forward paths."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
import hashlib
import json
from pathlib import Path
import numpy as np
import diagnostics
import formula
import panel

HERE=Path(__file__).resolve().parent
FROZEN="8948e18553c1299887626c0d4ca1c5b9f21e463568737e46856f1fe0196ebef0"
KINDS=("high","reversal","skip")


def simultaneous(contrasts,draws=5000,seed=41372):
    matrix=np.column_stack(list(contrasts.values()))
    n,m=matrix.shape
    if not np.isfinite(matrix).all() or n<16:
        raise ValueError("incomplete panel")
    rng=np.random.default_rng(seed)
    starts=rng.integers(n,size=(draws,(n+7)//8))
    idx=((starts[:,:,None]+np.arange(8))%n).reshape(draws,-1)[:,:n]
    counts=np.zeros((draws,n))
    np.add.at(counts,(np.arange(draws)[:,None],idx),1)
    estimate=matrix.mean(0)
    errors=(counts@(matrix-estimate))/n
    se=errors.std(0,ddof=1)
    valid=se>1e-12
    denom=np.where(valid,se,1)
    standardized=errors/denom
    peak=np.max(standardized,axis=1)
    cutoff=np.quantile(abs(standardized).max(1),.95,method="higher")
    result={}
    for i,name in enumerate(contrasts):
        lo,hi=estimate[i]+np.array([-1,1])*cutoff*se[i]
        p=(1+int(np.sum(peak>=estimate[i]/denom[i])))/(draws+1)
        result[name]=dict(estimate=float(estimate[i]),adjusted_p=p if valid[i] else 1.,
                          simultaneous95=[float(lo),float(hi)] if valid[i] else None)
    return result


def funded(data,t,x,basket=False):
    marks=[]
    stats=panel.portfolio(data,t,x,15,basket=basket,marks=marks)
    if len(marks)!=5*len(t)+2 or not np.all(np.diff(t)==5):
        raise ValueError("unexpected mark calendar")
    # Boundary marks precede the next rebalance. Include the final sale.
    boundaries=np.r_[marks[:-2:5],marks[-1]]
    growth=np.diff(np.log(boundaries))*252/5
    np.testing.assert_allclose(np.expm1(growth.mean()),stats["cagr"],atol=1e-12)
    return stats["cagr"],growth


def calculate(inference=simultaneous):
    if hashlib.sha256((HERE/"SELECTION_V1.md").read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=FROZEN:
        raise ValueError("registration changed")
    data=panel.panel()
    if panel.audit(data)["exclusions"]:
        raise ValueError("unmatched eligibility")
    _,days,o,c,_,inputs,div,_=data
    clock=np.broadcast_to(np.arange(len(c))[:,None],c.shape)
    times=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    t=times[78:]
    if len(t)!=170:
        raise ValueError("sample drift")
    y=panel.labels(o,div,times,5)
    features={}
    for k in ("momentum","risk","volume",*KINDS):
        a,_,_=formula.compute(formula.expression(k),inputs,dict.fromkeys(inputs,clock))
        features[k]=a[times]
    metrics={}
    contrasts={}
    cache={}
    baseline=features["momentum"][78:]
    basket=funded(data,t,baseline,True)
    for group in (*KINDS,"joint"):
        x={k:v for k,v in features.items() if k not in KINDS or group in (k,"joint")}
        scores,chosen=diagnostics.walk(x,y)
        scores["baseline"]=baseline
        paths={}
        summary={}
        for name,a in scores.items():
            ic=panel.corr(a,y[78:])
            orders=np.argsort(-a,axis=1,kind="stable")[:,:3].tobytes()
            if orders not in cache:
                cache[orders]=funded(data,t,a)
            cagr,growth=cache[orders]
            paths[name]=dict(ic=ic,growth=growth)
            summary[name]=[float(ic.mean()),cagr]
        paths["basket"]=dict(growth=basket[1])
        def compare(lhs,rhs):
            for measure,values in paths[rhs].items():
                contrasts[f"{group}/{lhs}-{rhs}/{measure}"]=paths[lhs][measure]-values
        for name in scores:
            if name!="baseline":
                compare(name,"baseline")
            if name=="best" or name.startswith("without_"):
                compare("ridge",name)
        for name in ("equal","ridge"):
            compare(name,"basket")
        metrics[group]=dict(selected=chosen,ic_and_cagr=summary)
    return dict(registration=FROZEN,first=days[t[0]],last=days[t[-1]],n=len(t),
                basket_cagr=basket[0],unique_orders=len(cache),models=metrics,
                contrasts=inference(contrasts))


if __name__=="__main__":
    report=calculate()
    if report!=calculate():
        raise ValueError("non-reproducible analysis")
    path=HERE/"selection_results.json"
    if path.exists():
        if report!=json.loads(path.read_text()):
            raise ValueError("saved report differs")
    else:
        path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(len(report["contrasts"]),"contrasts, exact replay",formula.digest(report))
