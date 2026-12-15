"""Versioned fixed downside-risk rule on matched bounded sector observations."""
import os
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
from pathlib import Path
import hashlib
import json
import math
import numpy as np
import block_sign
import diagnostics
import formula
import panel

HERE=Path(__file__).resolve().parent
PLAN="8129412bed626f4007614f81f7c90b0df6f2922437487cab8f72ca4bcdbf618e"
SEED=42301


def register():
    if hashlib.sha256((HERE/"RISK_V1.md").read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=PLAN:
        raise ValueError("risk registration changed")
    records=[json.loads(line) for line in Path("research/replication_first/cycles.jsonl").read_bytes().splitlines()]
    facts={str(r["cycle"]):r["findings"] for r in records if 418<=r["cycle"]<=423}
    if len(facts)!=6 or "passes=False" not in facts["421"]:
        raise ValueError("source drift")
    return dict(id="risk.downside.1",role="risk",registration=PLAN,parents=list(facts),
                family="signed shock variance",status="data audit",
                interpretation=dict(mechanism="Downside shocks may predict higher future squared returns"),
                target="mean daily squared total return t+1 open through t+6 open",
                clock="20:00 ET, last known entitlement and raw open through t",
                baseline="symmetric mean squared return ending at t over 20 sessions",
                universe=panel.PROTOCOL["universe"],limitations=panel.PROTOCOL["limitations"],
                formula=["weighted_second_moment","open_entitlement",20,1.5,.5],
                evidence=formula.digest(facts),inputs=panel.PROTOCOL["data"],seed=SEED,
                formula_hash=formula.digest(["weighted_second_moment","open_entitlement",20,1.5,.5]))


def forecast(r,t):
    if r.ndim!=2 or r.shape[1]!=9 or min(t)<20 or max(t)>len(r) or not np.isfinite(r).all():
        raise ValueError("invalid returns or history")
    # r[i] ends at session i+1. Last usable interval at decision t is r[t-1].
    window=r[t[:,None]+np.arange(-20,0)]
    symmetric=(window**2).mean(1)
    downside=(window**2*np.where(window<0,1.5,.5)).mean(1)
    if not np.isfinite(downside).all() or np.any(symmetric<=0) or np.any(downside<=0):
        raise ValueError("variance")
    return symmetric,downside


def evaluate(r,t):
    a,b=forecast(r,t)
    if max(t)+6>len(r):
        raise ValueError("immature")
    realized=(r[t[:,None]+np.arange(1,6)]**2).mean(1)
    delta=diagnostics.loss("risk",realized,a)-diagnostics.loss("risk",realized,b)
    return a,b,realized,delta


def scalar(data,t,residual):
    p,days,o,c,events,*_=data
    def interval(i):
        cash=[0.]*9
        for j,pay,rate in events.get(days[i],()):
            cash[j]+=rate
        row=[(float(o[i,j])-float(o[i-1,j])+cash[j])/float(o[i-1,j]) for j in range(9)]
        avg=sum(row)/9 if residual else 0
        return [v-avg for v in row]
    results=[]
    for i in t:
        past=[interval(k) for k in range(i-19,i+1)]
        future=[interval(k) for k in range(i+2,i+7)]
        date=[]
        for j in range(9):
            a=sum(x[j]**2 for x in past)/20
            b=sum(x[j]**2*(1.5 if x[j]<0 else .5) for x in past)/20
            y=sum(x[j]**2 for x in future)/5
            date.append((a,b,y,math.log(a/b)+y*(1/a-1/b)))
        results.append(date)
    return np.array(results)


def infer(gains,draws=9999,seed=SEED):
    if gains.shape!=(248,2):
        raise ValueError("unmatched dates")
    signs=np.random.default_rng(seed).choice([-1.,1.],size=(draws,31))
    return block_sign.pvalues(gains.reshape(31,8,2).sum(1),signs)


def books(data,t,a,b):
    out={}
    for name,x in (("symmetric",a),("downside",b),("retention",b),("basket",a)):
        out[name]={}
        for bp,delay in ((0,0),(5,0),(15,0),(15,1)):
            marks=[]
            record=panel.portfolio(data,t,-x,bp,name=="retention",delay,name=="basket",marks=marks,label=name)
            # Fold final close-to-liquidation stub into the last holding day.
            equity=np.r_[marks[:-2],marks[-1]]
            record["volatility"]=float(np.std(np.diff(equity)/equity[:-1],ddof=1)*math.sqrt(252))
            out[name][str(bp)+("late" if delay else "")]=record
    return out


def passes(book):
    for fee in ("15","15late"):
        base,alt=[book[k][fee] for k in ("symmetric","downside")]
        if (base["volatility"]-alt["volatility"]<.01 or alt["drawdown"]>base["drawdown"]
                or alt["cagr"]<base["cagr"]-.01):
            return False
    return True


def run():
    reg=register()
    data=panel.panel()
    if panel.audit(data)["exclusions"]:
        raise ValueError("coverage")
    _,days,o,_,_,_,div,_=data
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    r=(o[1:]+np.diff(div,axis=0))/o[:-1]-1
    contrasts=[]
    stats={}
    for name,x in (("total",r),("relative",r-r.mean(1,keepdims=True))):
        a,b,y,delta=evaluate(x,t)
        np.testing.assert_allclose(np.stack([a,b,y,delta],axis=2),scalar(data,t,name=="relative"),
                                   rtol=1e-8,atol=1e-10)
        if name=="total":
            portfolio=books(data,t,a,b)
        gain=delta.mean(1)
        contrasts.append(gain)
        stats[name]=dict(gain=float(gain.mean()),halves=[float(z.mean()) for z in np.array_split(gain,2)],
                         by_asset=dict(zip(data[0].SYMBOLS,delta.mean(0).tolist())),
                         years={year:float(gain[[days[i][:4]==year for i in t]].mean())
                                for year in map(str,range(2019,2024))})
    for row,p in zip(stats.values(),infer(np.column_stack(contrasts))):
        row["adjusted_p"]=float(p)
    primary=stats["total"]
    return dict(registration=reg,n=len(t),first=days[t[0]],last=days[t[-1]],statistics=stats,
                forecast_screen=primary["gain"]>=.01 and min(primary["halves"])>0 and primary["adjusted_p"]<=.05,
                portfolio_screen=passes(portfolio),books=portfolio,scalar_replay=True,
                status="exploratory only, no promotion")
