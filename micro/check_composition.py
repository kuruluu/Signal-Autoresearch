"""No inference, no market reads and no writes to the live ledger."""
from itertools import product
import json
from pathlib import Path
import sqlite3
import numpy as np
import composition as c
import formula
import pathway

def reject(fun):
    try:
        fun()
    except ValueError:
        return
    raise AssertionError("unsafe proposal passed")

def run():
    src=sqlite3.connect((Path(__file__).resolve().parent/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    db=sqlite3.connect(":memory:")
    src.backup(db)
    identities=set()
    prices=np.random.default_rng(101).lognormal(4,.1,(300,9))
    clock=np.broadcast_to(np.arange(len(prices))[:,None],prices.shape)
    def compute(tree,x):
        return formula.compute(tree,{"close":x},{"close":clock})[0]
    for name,(_,_,sign,*options) in c.SOURCES.items():
        p=c.packet(db,name)
        for near,far,width in product(*options):
            def ask(key,prompt,fields,choices):
                assert len(prompt.encode())<2100
                return dict(decision="propose",near=str(near),far=str(far),width=str(width),
                        mechanism="Averaging endpoints reduces temporary price noise",alternative="trading costs")
            r=c.propose(db,p,"fixture",ask)
            assert r["sign"]==sign
            c.validate(db,r)
            tree=r["formula"]
            identities.add(formula.identity(tree))
            a=compute(tree,prices)
            changed=prices.copy()
            changed[271:]*=10
            np.testing.assert_array_equal(a[252:271],compute(tree,changed)[252:271])
            np.testing.assert_allclose(a[270],[c.scalar(r,x,270) for x in prices.T],atol=1e-12)
        reject(lambda:c.validate(db,dict(r,sign=-sign)))
        reject(lambda:c.build(p,dict(r["interpretation"],near="-1")))
        assert c.propose(db,dict(p,facts={}),"fixture",ask)["status"]=="blocked"
        assert c.propose(db,p,"fixture",lambda *a:dict(decision="abstain"))["status"]=="retired"
        c.enqueue(db,pathway.add)
        key="N.compose1."+name
        packet=json.loads(db.execute("select packet from tasks where id=?",(key,)).fetchone()[0])
        result=pathway.run(db,key,packet,ask)
        assert result==r
        # Seed only isolated fixture state, including after live studies have finished.
        for _ in range(2):
            pathway.record(db,key,packet,r)
    assert len(identities)==32 and 54+3*len(identities)==c.FAMILY
    assert db.execute("select count(*) from tasks where id like 'N.compose1.%' and json_extract(packet,'$.stage')='design'").fetchone()[0]==4
    print("32 identities, scalar parity, future mutation, source drift, invalid lags, abstention and routing passed")

if __name__=="__main__":
    run()
