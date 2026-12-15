"""Offline checks using an isolated copy of the proposal rows."""
import json
import sqlite3
import tempfile
import numpy as np
from pathlib import Path
import activity_queue as q
import ledger
import pathway


def run():
    check=q.translation.idle_check()
    check()
    src=sqlite3.connect((q.wave.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    db=sqlite3.connect(":memory:")
    for table in ("tasks","stages"):
        db.execute(src.execute("select sql from sqlite_master where name=?",(table,)).fetchone()[0])
    db.executemany("insert into tasks(id,packet,result,status) values(?,?,?,'done')",
                   src.execute("select id,packet,result from tasks where id like 'D.activity_wave1.%'"))
    rng=np.random.default_rng(52)
    x=rng.normal(size=(248,9,3))
    y=2*x[:,:,0]+rng.normal(size=(248,9))
    pred=q.predictions(x,y)
    assert np.mean((pred-y[78:])**2)<1.3
    null=rng.normal(size=y.shape)
    assert np.mean((q.predictions(x,null)-null[78:])**2)>.8
    y[77:]+=200
    np.testing.assert_array_equal(q.predictions(x,y)[:26],pred[:26])
    with tempfile.TemporaryDirectory() as tmp:
        for batch in range(8):
            q.refill(db,pathway.add)
            q.refill(db,pathway.add)
            rows=db.execute("select id,packet from tasks where status='queued'").fetchall()
            assert len(rows)<=3
            if not rows:
                break
            for key,raw in rows:
                p=json.loads(raw)
                assert p==q.packet(db,p["name"],p["phase"])
                if key.endswith("burst.main") and p["name"]=="burst":
                    check()
                    with ledger.capture(key,Path(tmp)) as records:
                        result=pathway.run(db,key,p,None)
                        assert len(records)==2 and not result["promotion"]
                        print("real replay",result["gain"],result["net_gap"])
                    try:
                        q.execute(db,key,dict(p,operator="arbitrary"),None)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError("accepted tampering")
                elif p["phase"]=="design":
                    def ask(*args):
                        op="abstain" if p["name"]=="breadth" else "shock"
                        return dict(operator=op,mechanism="fixture",falsifier="fixture")
                    result=q.execute(db,key,p,ask)
                else:
                    result=dict(gain={},net_gap=0)
                db.execute("update tasks set result=?,status='done' where id=?",(json.dumps(result),key))
    assert db.execute("select count(*) from tasks where id like 'N.activity2.%'").fetchone()[0]==17
    db.execute("update tasks set status='failed' where id='N.activity2.burst.main'")
    q.refill(db,pathway.add)
    assert not db.execute("select 1 from tasks where status='queued'").fetchone()
    check()
    print("queue exhaustion, abstention, reproducibility, drift, controls and embargo passed")


if __name__=="__main__":
    run()
