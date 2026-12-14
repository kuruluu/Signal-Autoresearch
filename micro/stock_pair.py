"""Predeclared descriptive complementarity on the already viewed stock cohort."""
import json
import numpy as np
import discovery
import reviewed
import stock_revisit as revisit

FILES=("STOCK_PAIR.md","stocks_v2.json","stock_pair.py","stock_revisit.py","discovery.py","stock_reversal.py")
KEY="N.stock_pair.1"

def spec():
    return {name:reviewed.digest(reviewed.HERE/name) for name in FILES}

def enqueue(db,add):
    add(db,KEY,None,"stock_pair","P02_P06",dict(spec=spec()))

def bounds(w,y):
    norm=np.linalg.norm(w)
    if norm<1e-10:
        return np.zeros(2)
    return norm*revisit.bounded(w/norm,y)

def cell(base,momentum,high,y):
    if np.isfinite(y).sum()<3 or np.isinf(y).any():
        raise ValueError("invalid outcomes")
    def doubled(v):
        if not np.isfinite(v).all():
            raise ValueError("invalid predictor")
        return np.sign(v[:,None]-v).sum(1)
    combo=doubled(momentum)+doubled(high)
    rank=revisit.sr.unit_rank
    a,b=rank(momentum),rank(high)
    joint=rank(combo) if np.ptp(combo)>0 else np.zeros_like(combo)
    def residual(v,*controls):
        z=discovery.residual(v,list(controls))
        design=np.column_stack([np.ones(len(v)),*map(rank,controls)])
        target=rank(v) if np.ptp(v)>0 else np.zeros_like(v)
        ref=discovery.unit(target-design@np.linalg.lstsq(design,target,rcond=1e-10)[0])
        if np.max(abs(z-ref))>1e-8:
            raise ValueError("projection disagreement")
        return bounds(z,y)
    return dict(correlation=float(a@b),momentum=residual(momentum,base,high),
                proximity=residual(high,base,momentum),joint=residual(combo,base),
                vs_momentum=bounds(joint-a,y),vs_proximity=bounds(joint-b,y))

def summarize(rows):
    days=sorted(rows)
    groups=sorted(rows[days[0]])
    if len(days)!=37 or len(groups)<2 or any(sorted(r)!=groups for r in rows.values()):
        raise ValueError("panel drift")
    report={}
    for name in ("momentum","proximity","joint","vs_momentum","vs_proximity"):
        a=np.array([[rows[d][g][name] for g in groups] for d in days])
        path=a.mean(1)
        omitted=[float(np.delete(a,j,axis=1)[:,:,0].mean()) for j in range(len(groups))]
        report[name]=dict(bounds=path.mean(0).tolist(),lower=discovery.screen(path[:,0],4),
                          leave_one_out=[min(omitted),max(omitted)])
    lead=all(report[k]["lower"]["mean"]>.01 and min(report[k]["lower"]["halves"])>0
             for k in ("momentum","proximity")) and all(report[k]["bounds"][0]>0 for k in ("vs_momentum","vs_proximity"))
    corr=np.mean([r[g]["correlation"] for r in rows.values() for g in groups])
    return dict(status="exploratory",metrics=dict(dates=len(days),rank_overlap=float(corr),
                complementary=lead,**report),role="stock pair",promotion=False)

def run(packet):
    if packet["spec"]!=spec():
        raise ValueError("stock pair registration changed")
    rows={}
    def observe(day,group,*args):
        if group in rows.setdefault(day,{}):
            raise ValueError("duplicate sector")
        rows[day][group]=cell(*args)
    original=revisit.run(observe)
    if original!=json.loads((reviewed.HERE/"stocks_v2.json").read_bytes()):
        raise ValueError("parent replay mismatch")
    return summarize(rows)
