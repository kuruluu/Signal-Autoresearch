"""Carry waiting credit down dependency chains. Original arrival times remain auditable."""
import sqlite3
from pathlib import Path


def install(db):
    with db:
        db.execute("create table if not exists arrivals(id text primary key,actual real)")
        db.execute("insert or ignore into arrivals select id,added from stages")
        db.execute("""create trigger if not exists inherit_wait after insert on stages
            begin
                insert or ignore into arrivals values(new.id,new.added);
                update stages set added=min(added,coalesce(
                    (select added from stages where id=new.parent),added))
                    where id=new.id;
            end""")
        # Source -> explicit rule -> audit -> score -> verification -> diagnostics.
        for _ in range(5):
            db.execute("""update stages set added=(select added from stages p where p.id=stages.parent)
                where exists(select 1 from stages p where p.id=stages.parent and p.added<stages.added)""")


if __name__=="__main__":
    state=Path(__file__).resolve().parent/"state"
    db=sqlite3.connect((state/"lab.db").as_uri()+"?mode=rw",uri=True)
    def paused():
        flags=dict(db.execute("select name,value from settings"))
        return flags["mode"]=="pause" and flags["activity"]=="paused" and not db.execute(
            "select 1 from tasks where status='running'").fetchone()
    if not paused():
        raise SystemExit("Wait for worker checkpoint")
    path=state/"before-wait-credit.db"
    if not path.exists():
        with sqlite3.connect(path) as backup:
            db.backup(backup)
            assert backup.execute("pragma integrity_check").fetchone()[0]=="ok"
    db.execute("begin immediate")
    if not paused():
        raise SystemExit("Mode changed")
    install(db)
    print(db.execute("select count(*) from stages join arrivals using(id) where added<actual").fetchone()[0],
          "dependent tasks credited")
