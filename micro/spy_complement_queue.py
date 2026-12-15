"""Bounded design critiques for the fixed SPY additions."""
import json
import sqlite3
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTIONS={
    "gap":"How can ex-date cash contaminate overnight gap energy? Give a scalar identity.",
    "down":"Separate five-day downside energy from the trailing return control. Name a placebo.",
    "activity":"Explain a calendar confounder of five-day volume surprise and a control.",
    "timing":"Give a leakage check for open-to-open variance labels and closing predictors.",
    "redundancy":"How can we detect collinearity between three new features and the range baseline?",
    "power":"What should a failed 160-window test mean given 68 percent simulated power?"
}


def register(db):
    evidence=json.loads((HERE/"spy_power_result.json").read_bytes())
    assert evidence["review"]
    with db:
        for role,question in QUESTIONS.items():
            key="D.spycomp1."+role
            packet=dict(role=question,parent="SPY_COMPLEMENTS.md",
                        definition="SPY five-day variance. Controls include range, volatility and past returns.",
                        limitation="20:00 ET, next to sixth open. No orders. Control must name a falsifiable check.")
            raw=json.dumps(packet,sort_keys=True)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,23,?)",(key,raw))
            if db.execute("select packet from tasks where id=?",(key,)).fetchone()!=(raw,):
                raise ValueError("registration conflict")


if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=rw",uri=True,timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id glob 'D.spycomp1.*' group by status").fetchall())
