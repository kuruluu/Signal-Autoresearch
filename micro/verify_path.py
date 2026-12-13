"""Offline acceptance. Never change the worker's database or start inference."""
import json
import sqlite3
from unittest.mock import patch
import lab
import pathway
import formula as f
import transfer
import proposal_audit
import numpy as np


def controls():
    rng=np.random.default_rng(321)
    x=rng.lognormal(size=(340,9))
    t=np.broadcast_to(np.arange(len(x))[:,None],x.shape)
    def calc(tree,values=x,clock=t):
        return f.compute(tree,{"close":values},{"close":clock})[0]
    for bad in (["lag","close",-1],["mean","close",False],"../credentials","exec",["rank","open"]):
        try:
            calc(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    tree=f.expression("high")
    for delta in (-1,1):
        try:
            calc(tree,clock=t+delta)
        except ValueError:
            continue
        raise AssertionError("clock")
    for a in (0,np.nan,np.inf):
        y=x.copy()
        y[8,0]=a
        try:
            calc(tree,y)
        except ValueError:
            continue
        raise AssertionError("missing input")
    y=x.copy()
    y[300:]*=4
    np.testing.assert_equal(calc(tree)[:300],calc(tree,y)[:300])
    assert f.identity(tree)==f.identity(["neg",["ratio","price",["max","close",252]]])


def mock(key,prompt,fields,choices):
    return dict(kind="abstain" if key.endswith(f.digest("p06_sector_feasibility")[:14]) else "high",direction="+",
                mechanism="Cycle 358 price anchoring",alternative="sector exposure",
                condition="all eligible dates",falsification="no positive incremental IC",required="daily closes")


def run():
    controls()
    reply=mock("","",[],{})
    assert not proposal_audit.issues(reply,{"358":"Source text"})
    for field in ("condition","falsification","required","mechanism","alternative"):
        assert proposal_audit.issues(dict(reply,**{field:"none"}),{"358":"Source text"})
    assert proposal_audit.issues(reply,{"359":"Wrong cycle"})
    assert proposal_audit.issues(dict(reply,kind="pressure"),{"358":"Source text"})
    db=sqlite3.connect(":memory:")
    db.row_factory=sqlite3.Row
    lab.db.backup(db)
    lab.db=db
    for name,variants in transfer.MODIFIERS.items():
        packet=transfer.prepare(db,name)
        assert packet
        for modifier in [*variants,"abstain"]:
            def fixture(key,prompt,fields,choices):
                assert len(prompt.encode())<2100
                return dict(modifier=modifier,alternative="sector beta",falsifier="unstable sign",
                            mechanism="price pressure unwinds after temporary sales")
            r=transfer.propose(packet,"fixture",fixture)
            if modifier=="abstain":
                assert r["status"]=="retired"
                continue
            assert (r["kind"],r["sign"])==variants[modifier]
            x=np.random.default_rng(374).lognormal(size=(300,9))
            t=np.broadcast_to(np.arange(len(x))[:,None],x.shape)
            arrays=dict(close=x,volume=x+1,dollar=x*(x+1))
            a,_,_=f.compute(r["formula"],arrays,dict.fromkeys(arrays,t))
            assert np.isfinite(a[-1]).all()
    with db:
        for table in ("stages","checks","attempts","experiments","screens_v2","forward_v2"):
            db.execute("drop table if exists "+table)
        db.execute("delete from tasks where id like 'N.%'")
    pathway.initialize(db,include_designs=False)
    row=lab.next_task()
    assert json.loads(row["packet"])["source"]=="p06_sector_feasibility"
    db.execute("update tasks set status='running',tries=1 where id=?",(row[0],))
    lab.recover()
    assert lab.next_task()["error"]=="interrupted"
    with patch.object(lab,"ask",mock):
        for _ in range(5):
            assert lab.step()
        print(tuple(db.execute("select status,json_extract(result,'$.horizons.5.ic') from experiments").fetchone()))
        lab.step(row=db.execute("select * from tasks where id like 'N.%' and json_extract(packet,'$.source')='dividend_month_audit'").fetchone())
        assert db.execute("select count(*) from attempts where json_extract(proposal,'$.reopen') like '%overlap%'").fetchone()[0]==1
        pathway.initialize(db,include_designs=False)
        pathway.seed(db,"p06_audit")
        lab.step(row=db.execute("select * from tasks where json_extract(packet,'$.source')='p06_audit' and id like 'N.%'").fetchone())
        assert db.execute("select count(*) from experiments").fetchone()[0]==1
        assert db.execute("select count(*) from attempts where trial is not null").fetchone()[0]==2
        lab.step(row=db.execute("select * from tasks where id like 'N.%' and json_extract(packet,'$.stage')='diagnostics'").fetchone())
        rows=db.execute("select id,result from tasks where status='done' order by finished desc limit 3").fetchall()
        pathway.follow(db,99999,rows)
        lab.step(row=db.execute("select * from tasks where id='N.check.99999'").fetchone())
        assert db.execute("select outcome from checks where n=99999").fetchone()[0]
        print(pathway.summary(db))


if __name__=="__main__":
    run()
