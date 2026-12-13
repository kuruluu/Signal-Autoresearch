"""Offline integration, recovery, source drift and duplicate replay checks."""
import json
import sqlite3
from unittest.mock import patch
import lab
import pathway
import reviewed


def test():
    db=sqlite3.connect(":memory:")
    db.row_factory=sqlite3.Row
    lab.db.backup(db)
    lab.db=db
    with db:
        for name in ("reviewed_links","reviewed_studies"):
            db.execute("drop table if exists "+name)
        for name in ("arrivals","tasks","stages"):
            db.execute("delete from "+name+" where id like 'N.reviewed.%'")
    pathway.initialize(db)
    pathway.initialize(db)
    def count():
        return db.execute("select count(*) from tasks where id like 'N.reviewed.%'").fetchone()[0]
    assert count()==3
    original=[tuple(r) for r in db.execute("select * from experiments order by id")]
    for study in reviewed.STUDIES:
        key="N.reviewed."+study
        row=db.execute("select * from tasks where id=?",(key,)).fetchone()
        p=json.loads(row["packet"])
        with patch.object(reviewed,"manifest",return_value={}):
            try:
                reviewed.run(p)
            except ValueError:
                pass
            else:
                raise AssertionError("drift accepted")
        db.execute("update tasks set status='running',tries=1 where id=?",(key,))
        lab.recover()
        assert lab.step(row=db.execute("select * from tasks where id=?",(key,)).fetchone())
    pathway.initialize(db)
    assert count()==3
    items=reviewed.report(db)
    assert all(r["state"]=="reproduced" and not r["source_drift"] for r in items)
    assert original==[tuple(r) for r in db.execute("select * from experiments order by id")]
    print("Reproduced",[(r["study"],r["outcome"]["metrics"]) for r in items])
    name="liquidity.1"
    missing="micro/state/not-a-real-study-file"
    db.execute("update reviewed_studies set state='blocked',outcome=? where study=?",
               (json.dumps(dict(missing=missing)),name))
    reviewed.plan(db,lab.enqueue)
    assert count()==3
    with patch.object(reviewed.Path,"is_file",return_value=True):
        reviewed.plan(db,lambda *args:pathway.add(*args))
        reviewed.plan(db,lambda *args:pathway.add(*args))
    assert count()==4
    print("Interrupted replay, manifest drift, original registrations and single reopen passed")


if __name__=="__main__":
    test()
