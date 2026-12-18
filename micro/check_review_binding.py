"""Replay historical task selection locally. No live inference or review rewrites."""
import json
import sqlite3
import lab
import review_binding as b

def run():
    assert not b.restricted_advice(dict(retest="Keep the 2023 controls."))
    assert not b.restricted_advice(dict(diagnosis="2024 is sealed."))
    for text in ("Verify for 2024.", "use 2025Q1","20241231","place live orders"):
        assert b.restricted_advice(dict(adaptation=text))
    db=sqlite3.connect(":memory:")
    lab.db.backup(db)
    count=0
    for n,raw in db.execute("select * from reviews order by n").fetchall():
        parents=json.loads(raw)["tasks"]
        rows=[(k,db.execute("select result from tasks where id=?",(k,)).fetchone()[0]) for k in parents]
        def fixture(key,prompt,fields):
            assert len(prompt.encode())<=2300
            return {f:"retain" for f in fields}
        note=b.review(rows,lab.review_evidence,fixture,db)
        assert note["focus"] in parents and note["status"]=="advisory"
        db.execute("delete from reviews where n=?",(n,))
        db.execute("insert into reviews values(?,?)",(n,json.dumps(dict(tasks=parents,**note))))
        assert b.audit(db,n,parents)=="advisory"
        count+=1
    contexts={}
    for k,result in db.execute("select id,result from tasks where id like 'H%' and status='done'"):
        sample=b.review([(k,result)],lab.review_evidence,fixture,db)
        contexts[k]=sample["source_context"]
    assert "causalityunverified" in " ".join(contexts["H0212.0"])
    print("Context-bearing historical packets",sum(map(bool,contexts.values())),len(contexts))
    other=next(k for k in parents if k!=note["focus"])
    assert b.review(rows,lab.review_evidence,lambda *a:dict(diagnosis=other))["status"]=="quarantined"
    db.execute("update tasks set result='{}' where id=?",(note["focus"],))
    try:
        b.audit(db,n,parents)
    except ValueError:
        print(count,"historical task bindings checked, conflicting reference and changed evidence rejected")
        return
    raise AssertionError("accepted altered source")

if __name__=="__main__":
    run()
