"""Register distinct local design tasks after the within-name risk test."""
import json
import sqlite3
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTIONS={
    "slow":"How can a slow 63-day stock range comparator distinguish persistent risk from new information?",
    "entry":"Define first entry into a top-fifth range alert after an alert-free interval. Specify eligible controls.",
    "exit":"Test whether leaving a top-fifth range alert predicts risk normalization. Specify matched controls.",
    "turnover":"Define a cost hurdle for changing an existing risk allocation versus slow ranking. Include two-way costs.",
    "coverage":"How should missing 63-session history and delistings affect a matched risk comparison?",
    "placebo":"Design a negative control preserving sector and date and breaking name-specific timing."
}


def register(db):
    parent="range_within_result.json"
    data=json.loads((HERE/parent).read_bytes())
    assert set(data)=={"2022","2023"} and all(not v["passes"] for v in data.values())
    with db:
        for role,question in QUESTIONS.items():
            key="D.timing1."+role
            packet=dict(role=question,parent=parent,
                        definition="US stocks. Five-session absolute move >=5%. Within-name test failed both years.",
                        limitation="20:00 ET decision. Next open to sixth open. No trades. Start control with Reject if and give a measurable condition.",
                        evidence={k:v["within"] for k,v in data.items()})
            raw=json.dumps(packet,sort_keys=True,allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,21,?)",(key,raw))
            if db.execute("select packet from tasks where id=?",(key,)).fetchone()!=(raw,):
                raise ValueError("registration conflict")


if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=rw",uri=True,timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id glob 'D.timing1.*' group by status").fetchall())
