"""Post hoc decomposition. Reused observations, no parameter selection."""
import json
import sqlite3
import numpy as np
import activity_queue as q
import ledger
import formula

HERE=q.wave.HERE


def split(base,feature,y):
    """Remove only the centered breadth term, holding jointly fitted coefficients fixed."""
    if np.ptp(feature,axis=1).any():
        raise ValueError("expected a market-wide series")
    x=np.dstack((base,feature))
    full=q.predictions(x,y)
    shift=[]
    for i in range(78,len(y),26):
        train=x[:i-1].reshape(-1,x.shape[-1])
        target=y[:i-1].ravel()
        z=(train-train.mean(0))/train.std(0)
        beta=np.linalg.solve(z.T@z+10*np.eye(z.shape[1]),z.T@(target-target.mean()))
        shift.extend((feature[i:i+26]-train.mean(0)[-1])/train.std(0)[-1]*beta[-1])
    shift=np.array(shift)
    assert not np.ptp(shift,axis=1).any()
    return full,shift


def audit(check):
    t,y,base,features=q.wave.matrices(check)
    data=q.panel.panel()
    check()
    ref=q.predictions(base,abs(y))
    full,shift=split(base,features["breadth"],abs(y))
    preds=dict(control=ref,shift_only=ref+shift,refit_only=full-shift,trial=full)
    with sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True) as db:
        prior=json.loads(db.execute("select result from tasks where id='N.activity2.breadth.main' and status='done'").fetchone()[0])["books"]
    results={}
    def changed(a,b):
        return int(np.any(formula.ranks(a)!=formula.ranks(b),axis=1).sum())
    for name,pred in preds.items():
        check()
        capped=np.maximum(0,pred)
        for bp in (0,15):
            check()
            r=q.translation.simulate(data,t[78:],-capped,"buffered",bp,model="breadth-"+name)
            if bp==15 and name in prior and r!=prior[name]:
                raise ValueError("historical comparison changed")
            results[name+str(bp)]=dict(r,changed_dates=changed(np.maximum(0,ref),capped),
                floor_dates=int((pred<0).any(axis=1).sum()))
    if changed(ref,ref+shift) or changed(full-shift,full):
        raise ValueError("uncapped rank invariance failed")
    extra={}
    for bp in (0,15):
        a,b,c,d=[results[name+str(bp)]["ending"] for name in preds]
        extra[str(bp)]=dict(net=d-a,shift=((b-a)+(d-c))/2,refit=((c-a)+(d-b))/2)
    extra["observed_fee_savings"]=prior["control"]["fees"]-prior["trial"]["fees"]
    extra["turnover_reduction"]=1-prior["trial"]["turnover"]/prior["control"]["turnover"]
    check()
    return dict(books=results,dollars=extra)


if __name__=="__main__":
    with ledger.capture("breadth-audit"):
        result=audit(q.translation.idle_check())
    out=HERE/"breadth_audit_result.json"
    if out.exists() and json.loads(out.read_bytes())!=result:
        raise ValueError("audit drift")
    out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result["dollars"])
    for k,r in result["books"].items():
        print(k,r["changed_dates"],r["floor_dates"],r["ending"])
