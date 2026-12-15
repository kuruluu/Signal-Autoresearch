"""In-memory queue tests using actual proposals and isolated fixtures."""
import json
import sqlite3
import advisory_checks as a

db=sqlite3.connect(":memory:")
db.execute("create table tasks(id text primary key,priority,packet,status default 'queued',finished,result)")
src=sqlite3.connect((a.maximum.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
for row in src.execute("select id,priority,packet,status,finished,result from tasks where id like 'D.maximum%' or id like 'D.range%'"):
    if row[0]=="D.maximum1.asymmetry":
        db.execute("insert into tasks values(?,?,?,?,?,?)",row)
    elif a.identify(row[0]):
        db.execute("insert into tasks(id,priority,packet) values(?,?,?)",row[:3])
assert a.backfill(db)["D.maximum1.asymmetry"]=="flagged"
assert a.backfill(db)["D.maximum1.asymmetry"]=="flagged"
assert a.identify("D.friday1.depth") is None
wrong=dict(hypothesis="Lower relative returns",control="No control",data="daily",timing="today")
good=dict(hypothesis="Positive and negative shocks forecast absolute movement",control="Reject if error increases",
          data="daily closes",timing="next open")
assert not a.issues("maximum","asymmetry",good)
for family,roles in a.FAMILIES.items():
    for role in roles:
        key="D."+family+"1."+role
        p=json.loads(db.execute("select packet from tasks where id=?",(key,)).fetchone()[0])
        assert len(a.prompt(key,p).encode())<1000
        if key!="D.maximum1.asymmetry":
            assert a.inspect(db,key,p,wrong)=="flagged"
        retry="D."+family+"_review1."+role
        new=json.loads(db.execute("select packet from tasks where id=?",(retry,)).fetchone()[0])
        assert a.inspect(db,retry,new,wrong)=="unresolved"
        assert a.inspect(db,retry,new,wrong)=="unresolved"
        assert a.inspect(db,retry,new,good)=="evidence_conflict"
assert db.execute("select count(*) from tasks").fetchone()[0]==24
print("12 bounded requests. Repeated failures, unrelated routes and evidence conflicts checked.")

for role,claim,control in (
    ("gap","Gap size predicts absolute moves beyond intraday size","Reject on larger error"),
    ("downside","Extremes predict larger downside losses","Reject on worse error"),
    ("censoring","Missing outcomes can reverse the rank improvement","Reject if worst bound <=0")):
    valid=dict(good,hypothesis=claim,control=control)
    assert not a.issues("maximum",role,valid)
    key="D.maximum1."+role
    original=json.loads(src.execute("select result from tasks where id=?",(key,)).fetchone()[0])
    assert a.issues("maximum",role,original)
    assert a.prompt("D.maximum_review1."+role,a.retry_packet("maximum",role,key)).startswith(a.REPAIRS[role])
print("Three historical mismatches flagged and three aligned examples retained.")
