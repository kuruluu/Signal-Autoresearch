"""Exercise the queue on a planted, fully synthetic panel in isolated SQLite."""
import json
from pathlib import Path
import sqlite3
import sys
from unittest.mock import patch

import numpy as np
import composition as c
import formula
import panel
import pathway
import reassess


def fixture(reg):
    sys.path.extend([".",".research-deps"])
    from researchlab import p06_sector
    rng=np.random.default_rng(93516)
    dates=np.arange("2017-01-02","2023-12-31",dtype="datetime64[D]")
    days=dates[np.is_busday(dates)].astype(str).tolist()
    i=next(i for i,d in enumerate(days) if d.startswith("2019"))
    days=days[:i+21+248*5]
    shape=(len(days),9)
    close=55*np.exp(rng.normal(0,.009,shape).cumsum(0))
    volume=rng.uniform(1e5,5e5,shape)
    opens=close.copy()
    # Manufacture open-to-open returns from an independent scalar implementation.
    # Closes are exogenous. These paths are controls, never economic evidence.
    decisions=np.arange(i,len(days)-21,5)
    for t in decisions:
        val=np.array([c.scalar(reg,a,t) for a in close.T])*reg["sign"]
        opens[t+6]=opens[t+1]*(1+.006*formula.ranks(val))
    events={days[i+3]:[(1,days[i+8],.001)]}
    div=np.zeros(shape)
    div[i+3:,1]=.001
    inputs=dict(close=close,volume=volume,dollar=volume*close)
    spy=dict(opens=dict.fromkeys(days,300.),dividends={})
    return p06_sector,days,opens,close,events,inputs,div,spy


def run():
    db=sqlite3.connect(":memory:")
    src=sqlite3.connect((Path(__file__).resolve().parent/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    src.backup(db)
    src.close()
    # Keep local evidence and schema but never mix fixture signals with actual trials.
    for table in ("screens_v2","forward_v2","experiments","attempts","stages","tasks"):
        db.execute("delete from "+table)
    c.enqueue(db,pathway.add)
    root="N.compose1.distant"
    def ask(*args):
        return dict(decision="propose",near="63",far="240",width="10",
                    mechanism="Average away transient price noise before testing delayed reversal",
                    alternative="market exposure")
    def execute(suffix):
        key=root+suffix
        p=json.loads(db.execute("select packet from tasks where id=?",(key,)).fetchone()[0])
        result=pathway.run(db,key,p,ask)
        db.execute("update tasks set result=?,status='done' where id=?",
                   (json.dumps(result,allow_nan=False),key))
        pathway.record(db,key,p,result)
        return result
    reg=execute("")
    with patch.object(panel,"panel",return_value=fixture(reg)):
        assert execute(".A")["status"]=="registered"
        scored=execute(".A.T")
        assert scored["dates"]==248 and scored["status"]=="exploratory"
        primary=scored["horizons"]["5"]
        assert primary["ic"]>.99 and primary["adjusted_p"]>=150/2001-1e-12
        assert scored["books"]["candidate"]["15"]["fees"]>0
        verified=execute(".A.T.V")
        assert verified["status"]=="exploratory"
        diag=execute(".A.T.V.D1")
        assert len(diag["metrics"]["ridge"]["folds"])==7
        assert diag["discovery"]["screen"]["watch"]
        assert reassess.summary(db)["confirmed"]==0
        print("Isolated planted reversal passed registration, scoring, replay, funded accounting and 7 folds.")


if __name__=="__main__":
    run()
