"""Read-only, role-specific research routing. No writes to the trial or admission ledgers."""
from pathlib import Path
import hashlib
import json
import math
import sqlite3
import discovery
import reassess

HERE=Path(__file__).resolve().parent
STOCK="d1bdb6ef9caae1c50a526afb389dda5f70c619906237180c2b66a19eaa6351b2"
CASH_V2="3985b2ab2be241777c0d7261f7073e1f77341bf2bcdf0098abd74cfba0dc37de"
REPLICATE="replication"
WATCH="diagnostic"
HOLD="insufficient"

def positive(halves):
    return len(halves)==2 and all(math.isfinite(x) and x>0 for x in halves)

def residual(screen):
    return math.isfinite(screen["mean"]) and screen["mean"]>=.01 and positive(screen["halves"])

def stocks():
    raw=(HERE/"stocks_v2.json").read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(raw).hexdigest()!=STOCK:
        raise ValueError("stock eligibility input changed")
    original=json.loads(raw)
    updated=(HERE/"stock_cash_v2_result.json").read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(updated).hexdigest()!=CASH_V2:
        raise ValueError("stock cash correction changed")
    corrected=json.loads(updated)
    data=corrected["ranks"]
    if (data["source"]!=original["source"] or data["outcomes"]!=original["outcomes"]
            or data["plan"]!=discovery.PLAN or data["prior_added"]!=85):
        raise ValueError("wrong stock plan")
    out=[]
    for name,r in data["studies"].items():
        s=r["lower_screen"]
        if residual(s)!=s["watch"] or not math.isclose(s["mean"],r["residual_bounds"][0]):
            raise ValueError("inconsistent stock screen")
        out.append(dict(id=name,role="within-sector stock ranking",tier=REPLICATE if residual(s) else HOLD,
            correction=data["correction"],original_gain=original["studies"][name]["lower_screen"]["mean"],
            q4_lower=corrected["quarter"]["stats"][name]["bounds"][0],
            q4_dates=corrected["quarter"]["dates"],
            metric="lower residual IC",gain=s["mean"],halves=s["halves"],dates=data["primary_dates"],
            baseline="20-session strength",descriptive_se=s["descriptive_se"],omission_min=min(r["leave_one_sector_lower"]),
            next_task="N.stock_pair.1" if residual(s) else None))
    return out

def folds(m,kind,n):
    full=m["ridge"]
    reduced=m["without_"+kind]
    weights=[min(26,n-j) for j in range(0,n,26)]
    if len(weights)!=7 or len(full["folds"])!=7 or len(reduced["folds"])!=7:
        raise ValueError("incomplete folds")
    delta=[a-b for a,b in zip(full["folds"],reduced["folds"])]
    total=sum(a*b for a,b in zip(weights,delta))
    if not all(math.isclose(total/n,g,abs_tol=1e-10) for g in
               [full["ic"]-reduced["ic"],reduced["ridge_minus_ic"]]):
        raise ValueError("inconsistent paired IC")
    return total/n,sum(v>0 for v in delta),min((total-w*v)/(n-w) for w,v in zip(weights,delta))

def sector(db):
    screens=reassess.reports(db)
    for key,trial,raw,n in db.execute("""select t.id,e.id,t.result,json_extract(e.result,'$.dates')
        from tasks t join experiments e on e.id=json_extract(t.packet,'$.trial')
        where t.status='done' and t.id like 'N.%.D1' order by e.id"""):
        if trial not in screens:
            continue
        s=screens[trial]
        gain,wins,minimum=folds(json.loads(raw)["metrics"],s["kind"],n-78)
        if s["plan"]!=discovery.PLAN or not math.isclose(gain,s["incremental_ic"],abs_tol=1e-10):
            raise ValueError("ETF screen drift")
        joint=gain>=.01 and wins>=4
        tier=REPLICATE if joint or residual(s["screen"]) else WATCH if s["incremental_cagr"]>=.01 else HOLD
        if s["quarantine"]:
            tier="quarantined"
        yield dict(id="ETF "+s["kind"],trial=trial,role="sector ranking",tier=tier,
                   metric="ridge incremental IC" if joint else "residual IC",
                   gain=gain if joint else s["screen"]["mean"],dates=n-78 if joint else n,
                   baseline="ridge without feature" if joint else "momentum plus applicable components",
                   positive_folds=wins,min_ridge_gain_omitting_fold=minimum,
                   stress_cagr_change=s["incremental_cagr"],next_task=key+".O1")

def spy(db):
    trials={key:(json.loads(p),json.loads(r)["metrics"]) for key,p,r in db.execute(
        "select id,packet,result from tasks where status='done' and id like 'S1.%' order by id")}
    for key,(packet,m) in trials.items():
        passes=positive(m["halves"]) and min(m.get("gain_over_each",{"single":1}).values())>0
        parts=[]
        for kept,gain in m.get("gain_over_each",{}).items():
            other=trials.get("S1."+kept)
            if not other:
                continue
            p,s=other
            if (any(packet[k]!=p[k] for k in ("protocol","digest")) or s["n"]!=m["n"]
                or packet["definitions"][packet["names"].index(kept)]!=p["definitions"][0]
                or not math.isclose(gain,m["improvement"]-s["improvement"],abs_tol=1e-10)):
                raise ValueError("unmatched SPY ablation")
            halves=[a-b for a,b in zip(m["halves"],s["halves"])]
            if gain>0 and positive(halves):
                parts.append(dict(added=next(k for k in packet["names"] if k!=kept),baseline=kept,
                    gain=gain,halves=halves))
        yield dict(id=key,role="SPY one-session forecast",tier=REPLICATE if passes else WATCH if parts else HOLD,
                   metric="normalized MSE reduction",gain=m["improvement"],baseline="historical mean",
                   halves=m["halves"],dates=m["n"],marginal_only=parts)

def report(db):
    discovery.require_plan()
    rows=[*stocks(),*sector(db),*spy(db)]
    snapshot=json.loads((HERE/"translation_result.json").read_bytes())
    studies={v["trial"]:v for v in snapshot["studies"].values()}
    for row in rows:
        if row.get("trial") in studies:
            entry=studies[row["trial"]]
            row["portfolio_research"]="buffered ranks" if entry["forward_review"] and row["tier"]==REPLICATE else "withhold"
            row["buffered_stress_cagr"]=entry["full"]["buffered"]["15"]["cagr"]
            row["matched_control_cagr"]=snapshot["control"]["buffered"]["15"]["cagr"]
            row["matched_ic_gain"]=entry["ic_gain"]
        task=row.get("next_task")
        if task:
            state=db.execute("select status from tasks where id=?",(task,)).fetchone()
            row["follow_up"]=state[0] if state else "not scheduled"
    return dict(version=3,scope="Exploratory ranking and SPY return forecasts only. No admissions.",
                counts={tier:sum(r["tier"]==tier for r in rows) for tier in (REPLICATE,WATCH,HOLD,"quarantined")},
                rows=rows)

def lines(report,tier):
    for r in report["rows"]:
        if r["tier"]==tier:
            detail=""
            if "descriptive_se" in r:
                detail=f" | block SE {r['descriptive_se']:.4f}, worst sector omission {r['omission_min']:+.4f}"
            if "q4_lower" in r:
                detail+=f" | corrected dividends, Q4 sensitivity {r['q4_lower']:+.4f} ({r['q4_dates']} dates, provisional cash)"
            if "stress_cagr_change" in r:
                detail=f" | incremental stress CAGR {100*r['stress_cagr_change']:+.2f} pp, worst ridge fold omission {r['min_ridge_gain_omitting_fold']:+.4f}"
            if "portfolio_research" in r:
                detail+=f" | matched ridge IC gain {r['matched_ic_gain']:+.5f} | {r['portfolio_research']} (research only), buffered stress CAGR {100*r['buffered_stress_cagr']:.2f}% vs {100*r['matched_control_cagr']:.2f}%"
            if r.get("next_task"):
                detail+=" | follow-up "+r["follow_up"]
            yield r["id"]+" | "+r["metric"]+" "+format(r["gain"],"+.5f")+" vs "+r["baseline"]+" | "+str(r["dates"])+" dates"+detail

if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    db.execute("begin")
    print(json.dumps(report(db),indent=2,allow_nan=False))
