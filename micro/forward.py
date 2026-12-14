"""Reviewed prospective ETF ledger. No model or broker calls. Use inside with db:."""
import json,time,math,re
from datetime import datetime,timezone
import numpy as np
import discovery as ds
import reassess
from formula import digest

def require(ok):
    if not ok:
        raise ValueError("ineligible forward evidence")

def attestation(review,subject):
    # External human trust boundary. Hash binds the review to the exact content.
    require(review["approved"] is True and review["reviewer"].strip()
            and review["reviewer"].strip().casefold()!=review["producer"].strip().casefold() and review["producer"].strip()
            and review["digest"]==digest(subject))

def spec(db,trial,opens,fit=None):
    ds.require_plan()
    screen=reassess.reports(db)[trial]
    require(screen["leads"] and not screen["quarantine"] and screen["plan"]==ds.PLAN)
    raw=db.execute("select registration from experiments where id=?",(trial,)).fetchone()[0]
    registration=json.loads(raw)
    require(registration.get("family")!="compose1")
    require(len(opens)==801 and all(type(t)==int and datetime.fromtimestamp(t,timezone.utc).year>=2026
            and datetime.fromtimestamp(t,timezone.utc).weekday()<5 for t in opens)
            and all(80000<b-a<7*86400 for a,b in zip(opens,opens[1:])))
    # Exactly one estimand per trial. No choosing the better endpoint after observation.
    mode="paired_ridge" if "combination IC" in screen["leads"] else "residual"
    if mode=="paired_ridge":
        import paired_ridge
        paired_ridge.validate(registration,fit)
    else:
        require("residual ranking" in screen["leads"] and fit is None)
    model=digest(dict(registration=registration,mode=mode,fit=fit,screen=screen))
    return dict(trial=trial,model=model,opens=opens,plan=ds.PLAN,mode=mode,fit=fit)

def freeze(db,trial,opens,review,fit=None):
    subject=spec(db,trial,opens,fit)
    attestation(review,subject)
    now=time.time()
    require(now<opens[0] and db.execute("select count(*) from forward_v2").fetchone()[0]<54)
    if subject["mode"]=="paired_ridge":
        import paired_ridge
        reg=json.loads(db.execute("select registration from experiments where id=?",(trial,)).fetchone()[0])
        require(fit==paired_ridge.train(reg))
        now=time.time()
        require(now<opens[0])
    db.execute("create table if not exists predictions_v2(trial text,n integer,logged real,scores text,primary key(trial,n))")
    db.execute("insert into forward_v2 values(?,?,null)",(trial,json.dumps(dict(subject=subject,review=review,at=now))))

def read(db,trial):
    raw,decision=db.execute("select registration,decision from forward_v2 where trial=?",(trial,)).fetchone()
    reg=json.loads(raw)
    s=reg["subject"]
    require(decision is None and s==spec(db,trial,s["opens"],s["fit"]))
    attestation(reg["review"],s)
    return reg

def log(db,trial,model,scores,source_sha256=None):
    reg=read(db,trial)
    s=reg["subject"]
    now=time.time()
    n=db.execute("select count(*) from predictions_v2 where trial=?",(trial,)).fetchone()[0]
    x=np.asarray(scores,dtype=float)
    require(n<160 and s["model"]==model and max(reg["at"],s["opens"][5*n]-86400)<=now<s["opens"][5*n])
    if s["mode"]=="paired_ridge":
        import paired_ridge
        require(isinstance(source_sha256,str) and re.fullmatch("[0-9a-f]{64}",source_sha256))
        payload=dict(features=x.tolist(),source=source_sha256,pair=paired_ridge.predict(s["fit"],x).tolist())
    else:
        require(x.shape==(9,) and np.isfinite(x).all() and abs(np.mean(x))<1e-8
                and (np.linalg.norm(x)<1e-10 or abs(np.linalg.norm(x)-1)<1e-8))
        payload=x.tolist()
    db.execute("insert into predictions_v2 values(?,?,?,?)",(trial,n,now,json.dumps(payload,allow_nan=False)))

def evidence(db,trial,returns,source_sha256,funded=None):
    reg=read(db,trial)
    rows=list(map(tuple,db.execute("select n,logged,scores from predictions_v2 where trial=? order by n",(trial,))))
    require(len(rows)==160 and time.time()>reg["subject"]["opens"][-1] and re.fullmatch("[0-9a-f]{64}",source_sha256))
    y=np.asarray(returns,dtype=float)
    require(y.shape==(160,9) and np.isfinite(y).all() and (y>=-1).all())
    for i,(n,t,_) in enumerate(rows):
        entry=reg["subject"]["opens"][5*i]
        require(i==n and max(reg["at"],entry-86400)<=t<entry)
    return dict(reg=reg,rows=rows,returns=y.tolist(),source=source_sha256,funded=funded)

def evaluate(z,*,paired=False):
    z=np.asarray(z,dtype=float)
    require(z.shape==(160,) and np.isfinite(z).all() and max(abs(z))<=(2 if paired else 1)+1e-9)
    blocks=z.reshape(20,8).mean(1)
    # Enumerate all 2^20 block sign assignments using two halves.
    def sums(values):
        a=np.zeros(1)
        for v in values:
            a=np.concatenate([a+v,a-v])
        return a
    a,b=sums(blocks[:10]),np.sort(sums(blocks[10:]))
    p=float((len(b)-np.searchsorted(b,blocks.sum()-a-1e-12)).sum()/2**20)
    ok=z.mean()>=.02 and min(z[:80].mean(),z[80:].mean())>0 and p*54<=.05
    return dict(confirmed=bool(ok),mean=float(z.mean()),adjusted_p=min(1.,p*54))

def settle(db,trial,returns,source_sha256,review,funded=None):
    subject=evidence(db,trial,returns,source_sha256,funded)
    attestation(review,subject)
    x=[json.loads(r[2]) for r in subject["rows"]]
    s=subject["reg"]["subject"]
    target=ds.unit(ds.f.ranks(np.asarray(subject["returns"])))
    if s["mode"]=="paired_ridge":
        import paired_ridge
        for row in x:
            require(re.fullmatch("[0-9a-f]{64}",row["source"]) and
                    paired_ridge.predict(s["fit"],row["features"]).tolist()==row["pair"])
        pair=np.array([r["pair"] for r in x])
        ic=(ds.unit(ds.f.ranks(pair))*target[:,None,:]).sum(-1)
        result=evaluate(ic[:,0]-ic[:,1],paired=True)
        result.update(full_ic=float(ic[:,0].mean()),ablation_ic=float(ic[:,1].mean()))
    else:
        result=evaluate((np.asarray(x)*target).sum(1))
    result["mode"]=s["mode"]
    if funded is not None:
        require(funded["capital"]==10000 and re.fullmatch("[0-9a-f]{64}",funded["execution_sha256"])
                and all(math.isfinite(funded[k]) for k in ("net_cagr","drawdown","control1","control2"))
                and 0<=funded["drawdown"]<=1)
        if result["confirmed"] and funded["net_cagr"]-max(funded["control1"],funded["control2"])>=.01:
            result["funded"]=funded
    result.update(review=review,source=source_sha256,at=time.time())
    require(db.execute("update forward_v2 set decision=? where trial=? and decision is null",
                       (json.dumps(result,allow_nan=False),trial)).rowcount==1)
    return result
