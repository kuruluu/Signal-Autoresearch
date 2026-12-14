"""Verify routing and independent scalar parity without touching market observations."""
import json
import sqlite3
from pathlib import Path
import numpy as np
import extensions as ext
import formula
import pathway
import reference

def run():
    src=sqlite3.connect((Path(__file__).parent.resolve()/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    db=sqlite3.connect(":memory:")
    src.backup(db)
    names=set(pathway.MENU)|set(ext.RULES)
    assert len(names)==9==len({formula.identity(formula.expression(k)) for k in names})
    prices=np.random.default_rng(992).uniform(30,60,(320,3))
    clock=np.broadcast_to(np.arange(320)[:,None],prices.shape)
    for _ in range(2):
        ext.enqueue(db,pathway.add)
        for kind in ext.RULES:
            key="N.proxy2."+kind
            p=json.loads(db.execute("select packet from tasks where id=?",(key,)).fetchone()[0])
            assert ext.compile_rule(db,dict(p,sign=0))["status"]=="blocked"
            r=pathway.run(db,key,p,None)
            assert r["status"]=="data audit"
            x,_,w=formula.compute(r["formula"],{"close":prices},{"close":clock})
            for i in (w,319):
                expected=[reference.value(kind,{"close":c},i) for c in prices.T]
                np.testing.assert_allclose(x[i],expected,atol=1e-12)
            pathway.record(db,key,p,r)
    assert db.execute("select count(distinct trial) from attempts where id like 'N.proxy2.%'").fetchone()[0]==3
    assert db.execute("select count(*) from tasks where id like 'N.proxy2.%.A'").fetchone()[0]==3
    print("Three distinct source-linked audit paths. Scalar parity, drift and deduplication passed.")

if __name__=="__main__":
    run()
