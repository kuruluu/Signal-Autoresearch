"""Fixed-fit prospective comparator. No fitting on forecast or validation dates."""
import numpy as np
import diagnostics
import discovery
import formula
import panel

def columns(reg):
    kind=reg["kind"]
    return ["momentum",*discovery.COMPONENTS.get(kind,["risk","volume"]),kind]

def validate(reg,fit):
    if not isinstance(fit,dict) or fit.get("columns")!=columns(reg) or fit.get("trial")!=formula.digest(reg):
        raise ValueError("missing or unrelated ridge fit")
    for key,n in (("full",4),("without",3)):
        a=np.asarray(fit[key],float)
        if a.shape!=(n,) or not np.isfinite(a).all():
            raise ValueError("invalid coefficients")

def train(reg):
    data=panel.panel()
    if reg["protocol"]!=panel.PROTOCOL or panel.audit(data)["exclusions"]:
        raise ValueError("training source drift")
    days,inputs=data[1],data[5]
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    if len(t)!=248 or days[-1]>"2023-12-31":
        raise ValueError("training window drift")
    clock=np.broadcast_to(np.arange(len(days))[:,None],inputs["close"].shape)
    def col(tree):
        values,_,w=formula.compute(tree,inputs,dict.fromkeys(inputs,clock))
        if w>t[0]:
            raise ValueError("incomplete lookback")
        return values[t]
    names=columns(reg)
    x=[col(formula.expression(k)) for k in names[:-1]]+[reg["sign"]*col(reg["formula"])]
    z=diagnostics.design(x).reshape(-1,4)
    y=panel.labels(data[2],data[6],t,5)
    target=(y-y.mean(1,keepdims=True)).ravel()
    def fit(a):
        return np.linalg.solve(a.T@a+25*np.eye(a.shape[1]),a.T@target).tolist()
    return dict(trial=formula.digest(reg),columns=names,full=fit(z),without=fit(z[:,:3]),
                first=days[t[0]],last_exit=days[t[-1]+6],penalty=25,dates=len(t))

def predict(fit,features):
    x=np.asarray(features,float)
    if x.shape!=(9,4) or not np.isfinite(x).all():
        raise ValueError("expected nine peer rows and four signed raw features")
    z=diagnostics.design([x[:,j][None,:] for j in range(4)])[0]
    return np.stack([z@fit["full"],z[:,:3]@fit["without"]])
