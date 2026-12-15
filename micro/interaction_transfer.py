"""Reproduce the complete interaction family and check universe transfer."""
import hashlib
import json
from pathlib import Path
import sqlite3
import numpy as np
import activity_queue as q
import activity_report
import direction_transfer as dt
import etf_transfer
import ledger

HERE=Path(__file__).resolve().parent


def sources(db):
    choices=json.loads((HERE/"interaction_choices.json").read_bytes())
    if set(choices)!=set(q.wave.DEFS):
        raise ValueError("incomplete family")
    for name,registration in choices.items():
        stem=q.PREFIX+name+"."
        raw=db.execute("select result from tasks where id=? and status='done'",(stem+"design",)).fetchone()[0]
        if (hashlib.sha256(raw.encode()).hexdigest()!=registration["sha256"]
                or json.loads(raw)["operator"]!=registration["operator"]):
            raise ValueError("design drift")
        key=stem+"interaction"
        row=db.execute("select packet,result from tasks where id=? and status='done'",(key,)).fetchone()
        if not row or json.loads(row[0])!=q.packet(db,name,"interaction"):
            raise ValueError("unfinished or changed registration "+key)
        result=json.loads(row[1])
        activity_report.verify(key,result["books"])
        yield name,registration["operator"],result


def compare(name,op,inputs,data,t,check,cohort):
    base,features,y=inputs
    control,trial=q.matrices(base,features[name],op)
    if not np.array_equal(trial[:,:,:-1],control):
        raise ValueError("non-nested")
    books={}
    losses=[]
    for label,x in (("control",control),("trial",trial)):
        check()
        pred=q.predictions(x,y)
        losses.append(((pred-y[78:])**2).mean(1))
        books[label]=q.translation.simulate(data,t[78:],-np.maximum(pred,0),"buffered",15,
                model=cohort+"-"+name+"-"+op+"-"+label)
    gain=(losses[0]-losses[1])/losses[0].mean()
    stats=q.activity.describe(gain)
    idx=((np.random.default_rng(711).integers(170,size=(5000,22,1))+np.arange(8))%170).reshape(5000,-1)[:,:170]
    p=min(1.,48*(1+int((gain[idx].mean(1)-gain.mean()>=gain.mean()).sum()))/5001)
    a,b=books["trial"],books["control"]
    idle=a["idle"]-b["idle"]
    return dict(gain=stats,adjusted48=p,books=books,net_gap=a["cagr"]-b["cagr"],idle_gap=idle,
        predictive=bool(min(stats["halves"])>0 and p<=.05),
        economic=bool(a["cagr"]>b["cagr"] and abs(idle)<=.01 and a["drawdown"]<=b["drawdown"]))


def run(check):
    check()
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    trials=list(sources(db))
    check()
    sector=q.panel.panel()
    t,y,x,f=q.wave.matrices(check)
    check()
    style,u,labels=dt.cohort()
    check()
    transfer=etf_transfer.inputs()
    np.testing.assert_allclose(transfer[2],abs(labels),atol=1e-12,rtol=0)
    if [sector[1][i] for i in t]!=[style[1][i] for i in u]:
        raise ValueError("mismatched dates")
    result={}
    for name,op,old in trials:
        first=compare(name,op,(x,f,abs(y)),sector,t,check,"sector")
        if any(first[k]!=old[k] for k in ("gain","net_gap","idle_gap","books")):
            raise ValueError("sector drift")
        second=compare(name,op,transfer,style,u,check,"style")
        result[name]=dict(operator=op,sector=first,style=second,
             predictive=first["predictive"] and second["predictive"],
             economic=first["economic"] and second["economic"],promotion=False)
    check()
    return result


if __name__=="__main__":
    with ledger.capture("interaction-transfer"):
        report=run(q.translation.idle_check())
    path=HERE/"interaction_transfer_result.json"
    if path.exists() and report!=json.loads(path.read_bytes()):
        raise ValueError("transfer drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    for name,r in report.items():
        print(name,[(k,r[k]["gain"]["mean"],r[k]["net_gap"],r[k]["adjusted48"]) for k in ("sector","style")])
