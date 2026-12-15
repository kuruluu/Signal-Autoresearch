"""Bounded local activity research. Model text never supplies executable code."""
import hashlib
import json
from pathlib import Path
import numpy as np
import activity
import activity_wave1 as wave
import panel
import translation

PREFIX="N.activity2."
OPS={"relative_vol":"multiply by own trailing volatility minus sector mean",
     "shock":"multiply by absolute daily return divided by trailing volatility",
     "liquidity":"multiply by log share volume surprise"}
RULES=dict(clock="20:00 ET t, t+1 open to t+6 open, five sessions",
           target="absolute total return",control="wave1 + main effects for interactions",
           execution="10000 USD, buffered inverse forecast ranks, 15bp per side, T+2",
           family=12,role="exploratory only, no promotion",operators=OPS)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def sources(db,name):
    parents={}
    issues=[]
    frozen=json.loads(wave.OUT.read_bytes())[name]
    for role in ("replicate","risk"):
        key=f"D.{wave.SPEC}.{name}.{role}"
        row=db.execute("select packet,result from tasks where id=? and status='done'",(key,)).fetchone()
        if not row:
            return
        packet,result=map(json.loads,row)
        if (packet["parent"]!=wave.SPEC+"."+name or packet["definition"]!=wave.DEFS[name]
                or packet["relative_MSE_reduction"]!=frozen or
                not all(isinstance(result.get(k),str) and result[k].strip()
                        for k in ("timing","hypothesis","control","data"))):
            raise ValueError("invalid source "+key)
        parents[key]=digest([packet,result])
        timing=result["timing"].lower()
        hypothesis=result["hypothesis"].lower()
        if "20:00" not in timing or "t+6 open" not in timing:
            issues.append(role+" clock replaced")
        if "absolute" not in hypothesis:
            issues.append(role+" target fixed to magnitude")
        if "volume burst" in hypothesis:
            issues.append(role+" volume replaced with transaction count")
    return parents,issues


def packet(db,name,phase):
    src=sources(db,name)
    if src is None:
        return
    parents,issues=src
    parent=next(iter(parents))
    op="main"
    for prior in ("main","design"):
        if prior==phase:
            break
        parent=PREFIX+name+"."+prior
        row=db.execute("select result from tasks where id=? and status='done'",(parent,)).fetchone()
        if not row:
            return
        r=json.loads(row[0])
        parents[parent]=digest(r)
        if prior=="design":
            op=r["operator"]
            if op=="abstain":
                return
            if op not in OPS:
                raise ValueError("unknown interaction")
    files=("activity_queue.py","activity_wave1.py","activity.py","translation.py","panel.py","formula.py","ledger.py")
    code={f:hashlib.sha256((Path(__file__).parent/f).read_text().encode()).hexdigest() for f in files}
    return dict(parent=parent,source=wave.SPEC,stage="activity2",name=name,phase=phase,
                definition=wave.DEFS[name],parents=parents,issues=issues,operator=op,
                rules=RULES,code=code,inputs=panel.PROTOCOL["data"])


def refill(db,add):
    if db.execute("select 1 from tasks where status in ('queued','running') limit 1").fetchone():
        return
    # One bounded batch per idle transition. Never regenerate failures or abstentions.
    for phase in ("main","design","interaction"):
        count=0
        for name in wave.DEFS:
            key=PREFIX+name+"."+phase
            if db.execute("select 1 from tasks where id=?",(key,)).fetchone():
                continue
            p=packet(db,name,phase)
            if p:
                add(db,key,p.pop("parent"),p.pop("stage"),p.pop("source"),p)
                count+=1
            if count==3:
                return
        if count:
            return


def crosscheck(x,y):
    """Independent ridge calculation by augmented least squares."""
    out=[]
    for start in range(78,len(y),26):
        train=x[:start-1].reshape(-1,x.shape[2])
        mu,sd=train.mean(0),train.std(0)
        target=y[:start-1].ravel()
        a=np.vstack(((train-mu)/sd,np.sqrt(10)*np.eye(len(mu))))
        b=np.r_[target-target.mean(),np.zeros(len(mu))]
        beta=np.linalg.lstsq(a,b,rcond=None)[0]
        out.extend(target.mean()+(x[start:start+26]-mu)/sd@beta)
    return np.array(out)


def predictions(x,y):
    if not np.isfinite(x).all() or (x[:77].std((0,1))<1e-12).any():
        raise ValueError("invalid or constant feature")
    pred=activity.forecast(x,y)
    np.testing.assert_allclose(pred,crosscheck(x,y),atol=1e-11,rtol=1e-10)
    return pred


def matrices(base,f,op):
    if op=="main":
        return base,np.dstack((base,f))
    vol,move,liquidity=base[:,:,:3].transpose(2,0,1)
    z={"relative_vol":vol-vol.mean(1,keepdims=True),
       "shock":move/np.maximum(vol,1e-8),"liquidity":liquidity}[op]
    control=np.dstack((base,f)) if op=="liquidity" else np.dstack((base,f,z))
    return control,np.dstack((control,f*z))


def test(name,op):
    t,y,base,features=wave.matrices(lambda:None)
    data=panel.panel()
    if panel.audit(data)["exclusions"]:
        raise ValueError("panel eligibility drift")
    target=abs(y)
    a,b=matrices(base,features[name],op)
    ref,trial=[predictions(m,target) for m in (a,b)]
    loss=lambda pred: ((target[78:]-pred)**2).mean(1)
    delta=(loss(ref)-loss(trial))/loss(ref).mean()
    gain=activity.describe(delta)
    # One-sided centered date-block test. Conservative family correction,
    # descriptive only because the development observations were already seen.
    rng=np.random.default_rng(711)
    n=len(delta)
    idx=((rng.integers(n,size=(5000,22,1))+np.arange(8))%n).reshape(5000,-1)[:,:n]
    draws=delta[idx].mean(1)-delta.mean()
    adjusted=min(1.,RULES["family"]*(1+int((draws>=delta.mean()).sum()))/5001)
    if op=="main":
        if gain!=json.loads(wave.OUT.read_bytes())[name]:
            raise ValueError("wave 1 replay drift")
    books={}
    for label,pred in (("control",ref),("trial",trial)):
        books[label]=translation.simulate(data,t[78:],-np.maximum(pred,0),"buffered",15,
                                          model=name+"-"+op+"-"+label)
    gap=books["trial"]["cagr"]-books["control"]["cagr"]
    idle=books["trial"]["idle"]-books["control"]["idle"]
    return dict(status="exploratory",gain=gain,books=books,net_gap=gap,idle_gap=idle,
                adjusted_p=adjusted,comparable_idle=abs(idle)<=.01,verified="augmented least squares",dates=len(delta),
                replication="blocked pending independent universe",promotion=False)


def execute(db,key,p,ask):
    name,phase=p["name"],p["phase"]
    if (name not in wave.DEFS or phase not in ("main","design","interaction")
            or key!=PREFIX+name+"."+phase or p!=packet(db,name,phase)):
        raise ValueError("activity registration drift")
    if phase=="design":
        r=json.loads(db.execute("select result from tasks where id=?",(p["parent"],)).fetchone()[0])
        prompt=("Choose one plausible modifier of this ETF activity feature or abstain. "
                "Target absolute total return from t+1 open to t+6 open. Inputs at 20:00 ET t. "
                "Both main effects controlled. Give a mechanism and falsifier, no timing or direction changes. "
                +str((p["definition"],OPS,r["gain"],r["net_gap"])))
        reply=ask(key,prompt,["operator","mechanism","falsifier"],{"operator":[*OPS,"abstain"]})
        if reply["operator"] not in (*OPS,"abstain"):
            raise ValueError("unknown operator")
        return dict(status="advisory",kind=name,**reply)
    return dict(kind=name,issues=p["issues"],operator=p["operator"],**test(name,p["operator"]))
