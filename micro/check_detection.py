"""Isolated checks. Never insert control evidence into the research database."""
import sqlite3,json
from unittest.mock import patch
import numpy as np
import forward as f
import discovery as ds
import proposal_audit
import reassess
import paired_ridge

def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("accepted invalid evidence")

def approve(s):
    return dict(producer="test",reviewer="independent fixture",approved=True,digest=f.digest(s))

def check_fit(reg):
    from check_composition_path import fixture
    import panel
    # Only the fake price path generator needs endpoints. The actual fit is for the high feature.
    data=fixture(dict(interpretation=dict(near="0",far="126",width="5"),sign=1))
    with patch.object(panel,"panel",return_value=data):
        fit=paired_ridge.train(reg)
    _,days,o,c,_,inputs,div,_=data
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    X=[]
    dollar=inputs["dollar"]
    for i in t:
        X.append(np.column_stack([c[i]/c[i-126],np.std(c[i-19:i+1]/c[i-20:i],axis=0),
            dollar[i]/dollar[i-19:i+1].mean(0),c[i]/c[i-251:i+1].max(0)]))
    # Multiple peers can reach a high together. Use independent average ranks.
    x=np.array(X)
    def ranks(values):
        order=sorted(values)
        return [(order.index(v)+8-order[::-1].index(v))/2 for v in values]
    r=np.apply_along_axis(ranks,1,x)
    z=((r-4)/r.std(axis=1,keepdims=True)).reshape(-1,4)
    y=(o[t+6]+div[t+6]-div[t+1])/o[t+1]-1
    target=(y-y.mean(1,keepdims=True)).ravel()
    for k,n in (("full",4),("without",3)):
        a=np.vstack([z[:,:n],5*np.eye(n)])
        ref=np.linalg.lstsq(a,np.r_[target,np.zeros(n)],rcond=None)[0]
        np.testing.assert_allclose(fit[k],ref,atol=1e-12,rtol=1e-10)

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
    opens=list(f.forward_calendar.schedule("2032-01-06")[0])
    reject(lambda:f.forward_calendar.schedule("2026-12-01"))
    reject(lambda:f.forward_calendar.schedule("2032-01-01"))
    reject(lambda:f.forward_calendar.validate([opens[0]-1800]+opens[1:]))
    reject(lambda:f.forward_calendar.validate(opens[:1]+opens[2:]+[opens[-1]+86400]))
    assert len({o%86400 for o in opens})==2
    reject(lambda:f.spec(db,next(k for k,v in screens.items() if v["quarantine"]),opens))
    reject(lambda:f.spec(db,trial,[0]+opens[1:]))
    reject(lambda:f.spec(db,trial,opens))
    reg=json.loads(db.execute("select registration from experiments where id=?",(trial,)).fetchone()[0])
    check_fit(reg)
    fit=dict(columns=paired_ridge.columns(reg),trial=f.digest(reg),full=[0,0,0,1],without=[1,0,0])
    s=f.spec(db,trial,opens,fit)
    reject(lambda:f.freeze(db,trial,opens,dict(approve(s),approved=False),fit))
    reject(lambda:f.freeze(db,trial,opens,dict(approve(s),producer=" INDEPENDENT FIXTURE "),fit))
    with patch.object(paired_ridge,"train",return_value=fit):
        drift=dict(fit,full=[0,0,0,-1])
        reject(lambda:f.freeze(db,trial,opens,approve(f.spec(db,trial,opens,drift)),drift))
        f.freeze(db,trial,opens,approve(s),fit)
    x=ds.unit(np.arange(-4.,5.))
    y=np.tile(x*.01,(160,1))
    features=np.column_stack([-x,x*x,abs(x),x])
    h="a"*64
    with patch("forward.time.time",return_value=s["cutoffs"][0]-1):
        reject(lambda:f.log(db,trial,s["model"],features,h))
    with patch("forward.time.time",return_value=opens[0]):
        reject(lambda:f.log(db,trial,s["model"],features,h))
    with patch("forward.time.time",return_value=opens[0]-1):
        reject(lambda:f.log(db,trial,"drift",features,h))
        reject(lambda:f.log(db,trial,s["model"],x,h))
        reject(lambda:f.log(db,trial,s["model"],features))
    for i in range(160):
        with patch("forward.time.time",return_value=opens[5*i]-1):
            f.log(db,trial,s["model"],features,h)
    reject(lambda:f.evidence(db,trial,y,h))
    with patch("forward.time.time",return_value=opens[-1]+1):
        funded=dict(capital=10000,execution_sha256=h,net_cagr=.05,control1=.01,control2=.03,drawdown=.25)
        review=approve(f.evidence(db,trial,y,h,funded))
        reject(lambda:f.settle(db,trial,-y,h,review,funded))
        db.execute("savepoint negative_control")
        tied=features.copy()
        tied[:,0]=x
        payload=dict(features=tied.tolist(),source=h,pair=paired_ridge.predict(fit,tied).tolist())
        db.execute("update predictions_v2 set scores=?",(json.dumps(payload),))
        tied_review=approve(f.evidence(db,trial,y,h,funded))
        null=f.settle(db,trial,y,h,tied_review,funded)
        assert null["full_ic"]>.99 and not null["confirmed"] and null["mean"]==0 and "funded" not in null
        db.execute("rollback to negative_control")
        db.execute("release negative_control")
        result=f.settle(db,trial,y,h,review,funded)
        assert result["confirmed"] and result["mean"]>1.99
        reject(lambda:f.settle(db,trial,y,h,review,funded))
    a=reassess.summary(db)
    assert a["confirmed"]==a["contributors"]==1 and a["rankings"]=={"50":[trial],"30":[trial],"20":[]}
    print("Isolated forward controls passed")

if __name__=="__main__":
    run()
