"""Pre-open, cash-funded, matched ETF implementation audit. No broker access."""
import json
import sqlite3
from pathlib import Path
from bisect import bisect_right
import ledger
import numpy as np
import panel, diagnostics, preopen, formula, thermal

HERE=Path(__file__).resolve().parent
KINDS=("day_reversal","intermediate12","high")
POLICIES=("top3","retain4","rank","buffered")

def weights(row,policy,prior):
    if policy not in POLICIES or row.shape!=(9,) or not np.isfinite(row).all():
        raise ValueError("invalid policy or scores")
    if policy in ("rank","buffered"):
        return (9*formula.ranks(row)+5)/45
    order=np.argsort(-row,kind="stable").tolist()
    keep=[j for j in order[:4] if prior[j]>0] if policy=="retain4" else []
    selected=(keep+[j for j in order if j not in keep])[:3]
    w=np.zeros(9)
    w[selected]=1/3
    return w

def annual(factor,n):
    return float(factor**(252/n)-1)

def targets(w,prev,held,nav,policy,initial):
    if policy in ("rank","buffered"):
        target=np.floor(nav*w/prev).astype(int)
        if policy=="buffered" and not initial:
            inside=abs(held*prev/nav-w)<=.02
            target[inside]=held[inside]
        return target
    return np.where(w>0,np.floor(nav/3/prev),0).astype(int)

def research_target(kind,scores,previous_close,held,prior_nav,*,initial=False):
    """Target shares for one separate research book. Not an order or a combined allocation."""
    frozen=json.loads((HERE/"translation_result.json").read_bytes())
    if kind not in KINDS or not frozen["studies"][kind]["forward_review"]:
        raise ValueError("feature withheld from portfolio research")
    row,prev,shares=map(np.asarray,(scores,previous_close,held))
    if (prev.shape!=(9,) or shares.shape!=(9,) or not np.isfinite(prev).all() or min(prev)<=0
        or shares.dtype.kind not in "iu" or min(shares)<0 or not np.isfinite(prior_nav) or prior_nav<=0
        or (initial and (shares.any() or prior_nav!=10000))):
        raise ValueError("invalid account state")
    return targets(weights(row,"buffered",None),prev,shares,prior_nav,"buffered",initial)

@ledger.automatic
def simulate(data,t,scores,policy,bps,*,oracle_days=None,returns=None,model='test'):
    _,days,o,c,events=data[:5]
    if len(scores)!=len(t) or not np.all(np.diff(t)==5) or bps not in (0,5,15):
        raise ValueError("decision schedule or cost")
    plans={}
    prior=np.zeros(9)
    for day,row in zip(t,scores):
        prior=weights(row,policy,prior)
        plans[day+1]=prior
    start,end=t[0]+1,t[-1]+6
    mid=start+(end-start)//2
    cost=bps/10000
    cash=10000.
    held=np.zeros(9,dtype=int)
    unsettled={}
    equity=[cash]
    boundaries=[cash]
    if oracle_days is not None and (oracle_days not in (0,2) or bps or policy!="top3"):
        raise ValueError("diagnostic sizing only")
    idle=[]
    dollars=turns=0.
    missed=0
    name=f"{model}-{policy}-{bps}bp" if oracle_days is None else f"{model}-oracle{oracle_days}"
    h=ledger.book(data,name,cost,0 if oracle_days==0 else 2)
    for i in range(start,end+1):
        if h: h.day(i)
        for j,pay,rate in events.get(days[i],()):
            when=bisect_right(days,pay)
            unsettled[when]=unsettled.get(when,0.)+held[j]*rate
        cash+=unsettled.pop(i,0.)
        if i in plans:
            w=plans[i]
            prev=c[i-1]
            target=targets(w,prev,held,equity[-1],policy,i==start)
        if i==end:
            target=np.zeros(9,dtype=int)
        limit=np.floor(c[i-1]*102+1e-9)/100
        available=cash
        orders=target-held
        if oracle_days is not None:
            if oracle_days==0:
                cash+=float(np.maximum(-orders,0)@o[i])
                available=cash
            limit=o[i]
        for j in range(9):
            if orders[j]>0:
                unit=limit[j]*(1+cost)
                orders[j]=min(orders[j],int(available//unit))
                available-=orders[j]*unit
        if i>start and i in plans and oracle_days is None:
            boundaries.append(float(cash+sum(unsettled.values())+held@o[i]))
        for j,qty in enumerate(orders.tolist()):
            if not qty:
                continue
            px=o[i,j]
            if oracle_days is None and qty>0 and px>=limit[j]:
                if h: h.order(i,j,qty,px,limit[j],True)
                missed+=qty
                continue
            gross=abs(qty)*px
            dollars+=gross
            turns+=gross/equity[-1]
            if qty<0:
                if oracle_days!=0:
                    unsettled[i+2]=unsettled.get(i+2,0.)+gross*(1-cost)
            else:
                cash-=gross*(1+cost)
            if h: h.order(i,j,qty,px,limit[j] if oracle_days is None else '')
            held[j]+=qty
        if min(cash,available,held.min()) < -1e-8:
            raise ValueError("unfunded order")
        equity.append(float(cash+sum(unsettled.values())+held@c[i]))
        if i<end:
            idle.append((cash+sum(unsettled.values()))/equity[-1])
    if h: h.finish(equity[-1])
    if held.any():
        raise ValueError("terminal holdings")
    if oracle_days is not None:
        return annual(equity[-1]/10000,end-start)
    boundaries.append(equity[-1])
    midpoint=boundaries[len(t)//2]
    if returns is not None:
        returns.extend(np.diff(np.log(boundaries)).tolist())
    return dict(cagr=annual(equity[-1]/10000,end-start),ending=equity[-1],
                halves=[annual(midpoint/10000,mid-start),annual(equity[-1]/midpoint,end-mid)],
                drawdown=float(max(1-equity/np.maximum.accumulate(equity))),
                turnover=float(dollars),fees=float(dollars*cost),missed=missed,
                traded_nav_per_year=float(turns*252/(end-start)),idle=float(np.mean(idle)))

def ideal(x,y):
    ordered=np.take_along_axis(y,np.argsort(-x,axis=1,kind="stable"),axis=1)
    thirds=ordered.reshape(len(y),3,3).mean(-1)
    return dict(ic=float(panel.corr(x,y).mean()),thirds_bp=(thirds.mean(0)*1e4).tolist(),
                cagr=annual(np.prod(1+thirds[:,0]),5*len(y)))

def compare(data,t,scores,check,paths,model):
    result={}
    for policy in POLICIES:
        result[policy]={}
        for b in (0,5,15):
            check()
            result[policy][str(b)]=simulate(data,t,scores,policy,b,model=model,
                returns=paths.setdefault(policy,[]) if b==15 else None)
    for d in (0,2):
        check()
        result["oracle"+str(d)]=simulate(data,t,scores,"top3",0,oracle_days=d,model=model)
    np.testing.assert_allclose(result["oracle2"],panel.portfolio(data,t,scores,0,label=model+"-crosscheck")["cagr"],atol=1e-10)
    return result

def interval(x,y):
    n=len(x)
    assert len(y)==n==170
    rng=np.random.default_rng(711)
    changes=[]
    for _ in range(50):
        idx=((rng.integers(0,n,(100,22,1))+np.arange(8))%n).reshape(100,-1)[:,:n]
        def growth(v):
            return np.expm1(np.mean(np.asarray(v)[idx],axis=1)*252/5)
        changes.extend(growth(x)-growth(y))
    return np.quantile(changes,[.025,.975]).tolist()

def decision(full,base):
    trial=full["buffered"]["15"]
    ref=base["buffered"]["15"]
    old=full["top3"]["15"]
    return dict(beats_original=trial["cagr"]>old["cagr"],
                beats_control=trial["cagr"]>ref["cagr"],
                base_cost=full["buffered"]["5"]["cagr"]>base["buffered"]["5"]["cagr"],
                both_halves=all(a>b for a,b in zip(trial["halves"],ref["halves"])),
                drawdown=trial["drawdown"]<=old["drawdown"])

def run(db,check):
    check()
    data=panel.panel()
    if panel.audit(data)["exclusions"]:
        raise ValueError("unexpected exclusions")
    days=data[1]
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    y=panel.labels(data[2],data[6],t,5)
    test=t[78:]
    report=dict(first=days[test[0]+1],last=days[test[-1]+6],dates=len(test),
                spy=preopen.passive(data,test),studies={})
    for kind in KINDS:
        check()
        trial,raw,old,screen=db.execute("""select e.id,e.registration,t.result,s.report from experiments e
            join tasks t on json_extract(t.packet,'$.trial')=e.id join screens_v2 s on s.trial=e.id
            where t.id like '%.O1' and t.status='done' and json_extract(e.registration,'$.kind')=?""",(kind,)).fetchone()
        reg=json.loads(raw)
        if reg["protocol"]!=panel.PROTOCOL:
            raise ValueError("protocol drift")
        scores,_=diagnostics.walk(diagnostics.features(reg,data,t),y)
        for label,key in (("control","without_"+kind),("full","ridge")):
            x=scores[key]
            if label=="control" and "control" in report:
                np.testing.assert_array_equal(x,control)
                books=report["control"]
            else:
                paths={}
                books=compare(data,test,x,check,paths,'control' if label=='control' else kind)
                books["ideal"]=ideal(x,y[78:])
                if label=="control":
                    control_paths=paths
                    control=x
                    report["control"]=books
            for metric in ("turnover","fees","ending","missed","cagr","drawdown"):
                np.testing.assert_allclose(books["top3"]["15"][metric],json.loads(old)["books"][key][metric],
                                           rtol=1e-10,atol=1e-10)
        a=report["control"]
        delta=books["ideal"]["ic"]-a["ideal"]["ic"]
        np.testing.assert_allclose(delta,json.loads(screen)["incremental_ic"],atol=1e-10)
        gross=books["top3"]["0"]["cagr"]-a["top3"]["0"]["cagr"]
        net=books["top3"]["15"]["cagr"]-a["top3"]["15"]["cagr"]
        frictionless=books["ideal"]["cagr"]-a["ideal"]["cagr"]
        gates=decision(books,a)
        immediate=books["oracle0"]-a["oracle0"]
        settlement=books["oracle2"]-a["oracle2"]
        ci={p:interval(paths[p],control_paths[p]) for p in ("top3","buffered")}
        ci["buffered_vs_original"]=interval(paths["buffered"],paths["top3"])
        report["studies"][kind]=dict(trial=trial,full=books,ic_gain=delta,ideal_gap=frictionless,
             sizing_and_rounding=immediate-frictionless,settlement=settlement-immediate,
             preopen_limits=gross-settlement,paired_intervals=ci,
             funded_gross_gap=gross,implementation=gross-frictionless,friction=net-gross,net_gap=net,
             gates=gates,forward_review=all(gates.values()),promotion=False)
    return report

def idle_check():
    state=HERE/"state"
    db=sqlite3.connect((state/"lab.db").as_uri()+"?mode=ro",uri=True)
    guard=thermal.Guard(state)
    def check():
        if (guard.marker.exists() or guard.sample()[0] not in ("cool","warm") or
            db.execute("select value from settings where name='mode'").fetchone()[0]!="pause" or
            db.execute("select value from settings where name='activity'").fetchone()[0]!="paused"):
            raise RuntimeError("wait for guarded idle slot")
    return check


if __name__=="__main__":
    state=HERE/"state"
    db=sqlite3.connect((state/"lab.db").as_uri()+"?mode=ro",uri=True)
    check=idle_check()
    with ledger.capture('translation'):
        result=run(db,check)
        check()
    check()
    (state/"TRANSLATION.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print(result["first"],result["last"],result["dates"])
