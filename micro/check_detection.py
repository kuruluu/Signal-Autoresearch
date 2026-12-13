"""Isolated checks. Never insert control evidence into the research database."""
import sqlite3,json
from unittest.mock import patch
import numpy as np
import forward as f
import discovery as ds
import proposal_audit
import reassess

def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("accepted invalid evidence")

def approve(s):
    return dict(producer="test",reviewer="independent fixture",approved=True,digest=f.digest(s))

def run():
    ds.require_plan()
    assert not proposal_audit.compatible({"143":"Calendar seasonality"})
    assert "pressure" in proposal_audit.compatible({"1":"Volume and reversal"})
    assert not f.evaluate(np.zeros(160))["confirmed"]
    assert not f.evaluate(np.tile([.1,-.1],80))["confirmed"]
    reject(lambda:f.evaluate([np.nan]*160))
    reject(lambda:f.evaluate([.2]*159))
    db=sqlite3.connect(":memory:")
    live=sqlite3.connect((ds.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    live.backup(db)
    reassess.init(db)
    db.execute("delete from forward_v2")
    db.execute("drop table if exists predictions_v2")
    screens=json.loads((ds.HERE/"reassessment_v2.json").read_text())["screens"]
    trial=next(k for k,v in screens.items() if v["kind"]=="high")
    for k,v in screens.items():
        if not db.execute("select 1 from screens_v2 where trial=?",(k,)).fetchone():
            reassess.store(db,k,v)
    opens=[int(t.astype(int))*86400+14*3600 for t in np.busday_offset(np.datetime64("2032-01-05"),np.arange(801))]
    reject(lambda:f.spec(db,next(k for k,v in screens.items() if v["quarantine"]),opens))
    reject(lambda:f.spec(db,trial,[0]+opens[1:]))
    s=f.spec(db,trial,opens)
    reject(lambda:f.freeze(db,trial,opens,dict(approve(s),approved=False)))
    f.freeze(db,trial,opens,approve(s))
    x=ds.unit(np.arange(-4.,5.))
    y=np.tile(x*.01,(160,1))
    with patch("forward.time.time",return_value=opens[0]):
        reject(lambda:f.log(db,trial,s["model"],x))
    with patch("forward.time.time",return_value=opens[0]-1):
        reject(lambda:f.log(db,trial,"drift",x))
    for i in range(160):
        with patch("forward.time.time",return_value=opens[5*i]-1):
            f.log(db,trial,s["model"],x)
    h="a"*64
    reject(lambda:f.evidence(db,trial,y,h))
    with patch("forward.time.time",return_value=opens[-1]+1):
        funded=dict(capital=10000,execution_sha256=h,net_cagr=.05,control1=.01,control2=.03,drawdown=.25)
        review=approve(f.evidence(db,trial,y,h,funded))
        reject(lambda:f.settle(db,trial,-y,h,review,funded))
        assert f.settle(db,trial,y,h,review,funded)["confirmed"]
        reject(lambda:f.settle(db,trial,y,h,review,funded))
    a=reassess.summary(db)
    assert a["confirmed"]==a["contributors"]==1 and a["rankings"]=={"50":[trial],"30":[trial],"20":[]}
    print("Isolated forward controls passed")

if __name__=="__main__":
    run()
