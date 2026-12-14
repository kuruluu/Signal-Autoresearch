"""Exercise eligibility on an isolated copy, including false positives and missing evidence."""
import json
import sqlite3
import eligibility as e
import pathway

def run():
    db=sqlite3.connect(":memory:")
    db.row_factory=sqlite3.Row
    live=sqlite3.connect((e.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    live.backup(db)
    live.close()
    before=db.total_changes
    rows=e.report(db)["rows"]
    assert db.total_changes==before
    indexed={r["id"]:r for r in rows}
    assert len(rows)==len(indexed)
    assert indexed["P02_momentum"]["tier"]==indexed["P06_proximity"]["tier"]==e.REPLICATE
    assert indexed["P28_low_volatility"]["tier"]==e.HOLD
    assert indexed["ETF pressure"]["tier"]==indexed["ETF strength"]["tier"]=="quarantined"
    high=indexed["ETF high"]
    assert high["tier"]==e.REPLICATE and high["stress_cagr_change"]<0
    assert high["min_ridge_gain_omitting_fold"]>0
    assert not e.residual(dict(mean=.4,halves=[.9,-.1]))
    assert not e.residual(dict(mean=.009,halves=[.009,.009]))
    pair="S1.momentum+drawdown"
    assert indexed[pair]["tier"]==e.WATCH and indexed[pair]["gain"]<0
    assert indexed["S1.reversal+closure"]["tier"]==e.HOLD
    db.execute("update tasks set status='queued' where id='S1.momentum'")
    assert next(r for r in e.spy(db) if r["id"]==pair)["tier"]==e.HOLD
    db.execute("update tasks set status='done', packet=json_set(packet,'$.digest','changed') where id='S1.momentum'")
    try:
        list(e.spy(db))
    except ValueError:
        pass
    else:
        raise AssertionError("drifted SPY control accepted")
    # Normalize scheduler rotation for the fixture only.
    db.execute("update tasks set status='queued' where id like 'N.%'")
    db.execute("update tasks set status='done',finished=1e12 where id='H0212.0'")
    for key in ("N.stock_pair.1",high["next_task"],"N.common_spreads.1"):
        assert pathway.choose(db)["id"]==key
        db.execute("update tasks set status='done' where id=?",(key,))
    print("Read-only retrospective routing, directional controls, source quarantine and queue priority passed")

if __name__=="__main__":
    run()
