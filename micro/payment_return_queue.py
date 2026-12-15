"""Bounded proposals only. Prior realized activity is never a decision input."""
import hashlib
import json
import sqlite3
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTIONS={
    "direction":"Specify a directional five-session payer minus peer return prediction and economic rationale.",
    "placebo":"Specify a negative control for calendar clustering in payer minus peer five-session returns.",
    "selection":"Specify a falsification for peer selection bias using only pre-decision daily prices and volume."
}


def register(db):
    parent=HERE/'DIVIDEND_VOLUME.md'
    raw=parent.read_bytes()
    assert b'-2.76' in raw and b'-3.08' in raw
    with db:
        for role,question in QUESTIONS.items():
            key='D.paymentreturn1.'+role
            packet=dict(role=question,parent=parent.name,digest=hashlib.sha256(raw).hexdigest(),
                        definition='2022 and 2023 US dividend payers saw lower subsequent volume than sector peers. Return effect unknown.',
                        limitation='Research only. End 2023. Decide after payment and processing, before next open. No future volume. Include rejection criterion.')
            content=json.dumps(packet,sort_keys=True)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,24,?)",(key,content))
            if db.execute('select packet from tasks where id=?',(key,)).fetchone()[0]!=content:
                raise ValueError('registration conflict')


if __name__=='__main__':
    db=sqlite3.connect((HERE/'state/lab.db').as_uri()+'?mode=rw',uri=True,timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id glob 'D.paymentreturn1.*' group by status").fetchall())
