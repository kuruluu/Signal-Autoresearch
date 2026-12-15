"""Exercise production routing without writing synthetic tasks to worker state."""
import json
import sqlite3
import pathway
import friday_queue as fq
from translation import idle_check


def check():
    guard=idle_check()
    guard()
    a=dict(ap=100.01,bp=100.)
    assert fq.pieces(a,a)==(0.,0.)
    assert fq.bounds(None,None)==(-10.,10.)
    db=sqlite3.connect(":memory:")
    db.executescript("""create table tasks(id text primary key,priority,packet,status default 'queued',result);
        create table stages(id text primary key,parent,stage,added,source);""")
    fq.design.register(db)
    fq.refill(db,pathway.add)
    assert not db.execute("select * from stages").fetchall()
    reply=json.dumps(dict(hypothesis="test",control="paired",timing="prior",data="quotes"))
    db.execute("update tasks set status='done',result=?",(reply,))
    for _ in range(2):
        fq.refill(db,pathway.add)
    tasks=db.execute("select id,packet from tasks where id like 'N.%'").fetchall()
    assert len(tasks)==6 and db.execute("select count(*) from stages").fetchone()[0]==6
    def mock(key,prompt,fields):
        return dict.fromkeys(fields,"fixture")
    for key,raw in tasks:
        guard()
        p=json.loads(raw)
        result=pathway.run(db,key,p,mock)
        pathway.record(db,key,p,result)
        assert not result["promotion"]
        assert ("review" in result)==(p["name"] not in fq.BLOCKED)
        print(key,result["metrics"])
        try:
            pathway.run(db,key,dict(p,code="changed"),mock)
        except ValueError:
            continue
        raise AssertionError("accepted modified packet")


if __name__=="__main__":
    check()
