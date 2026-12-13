"""Isolated queue and planted controls for the first risk trial."""
import risk
import json
import sqlite3
import numpy as np


def controls():
    rng=np.random.default_rng(413)
    t=np.arange(20,248*26,26)
    counts=[0,0]
    for trial in range(100):
        r=rng.normal(0,.01,size=(26*248,9))
        a,b=risk.forecast(r,t)
        shocks=rng.normal(size=(248,5,9))
        for i,variance in enumerate((a,b)):
            r[t[:,None]+np.arange(1,6)]=shocks*np.sqrt(variance[:,None,:])
            gains=[]
            for series in (r,r-r.mean(1,keepdims=True)):
                gains.append(risk.evaluate(series,t)[-1].mean(1))
            p=risk.infer(np.column_stack(gains),999,trial)
            counts[i]+=int(p[0]<=.05 and gains[0].mean()>=.01
                           and min(v.mean() for v in np.array_split(gains[0],2))>0)
    print("100 symmetric and 100 asymmetric fixtures, forecast screens passed",counts)
    x=r.copy()
    x[t[90]:]*=-3
    for ref,test in zip(risk.forecast(r,t),risk.forecast(x,t)):
        np.testing.assert_equal(ref[:91],test[:91])
    for bad in (np.nan,np.inf):
        r[1,0]=bad
        try:
            risk.forecast(r,t)
        except ValueError:
            continue
        raise AssertionError("invalid input")


def integration():
    import lab
    import pathway
    db=sqlite3.connect(":memory:")
    db.row_factory=sqlite3.Row
    lab.db.backup(db)
    lab.db=db
    key="N.risk.downside.1"
    with db:
        for table in ("tasks","arrivals","attempts","stages"):
            db.execute("delete from "+table+" where id like ?",(key+"%",))
        db.execute("delete from experiments where id='risk.downside.1'")
    pathway.initialize(db)
    for suffix in ("",".T",".T.V"):
        row=db.execute("select * from tasks where id=?",(key+suffix,)).fetchone()
        assert row and row["status"]=="queued"
        lab.step(row=row)
    pathway.initialize(db)
    assert db.execute("select count(*) from tasks where id like ?",(key+"%",)).fetchone()[0]==3
    trial=db.execute("select status,result from experiments where id='risk.downside.1'").fetchone()
    result=json.loads(trial[1])
    assert trial[0] in ("inconclusive","promising")
    out=risk.HERE/"risk_result.json"
    if out.exists():
        assert json.loads(out.read_text())==result
    else:
        out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(trial[0],risk.formula.digest(result))


if __name__=="__main__":
    controls()
    integration()
