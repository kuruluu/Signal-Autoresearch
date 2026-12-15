"""Register three bounded critiques of the failed term slope screen."""
import json
import sqlite3
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTIONS={
    "timing":"Give a falsifiable check for prior-session VIX3M availability on publication holidays.",
    "dependence":"Give a synthetic null check for false positives with persistent slope and expanding OLS.",
    "transfer":"Describe a distinct liquidity outcome with an observable execution benchmark, not a return reversal."
}


def register(db):
    scores=json.loads((HERE/"spy_term_result.json").read_bytes())
    assert all(not scores[k]["passed"] for k in ("early","late"))
    with db:
        for role,question in QUESTIONS.items():
            key="D.spyterm1."+role
            packet=dict(role=question,parent="SPY_TERM.md",
                        definition="Lag log(VIX3M/VIX) increased SPY five-day return MSE 2.13% and 0.41% vs controls.",
                        limitation="No retuning. No orders. End 2023. Name one concrete negative control.")
            raw=json.dumps(packet,sort_keys=True)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,24,?)",(key,raw))
            if db.execute("select packet from tasks where id=?",(key,)).fetchone()!=(raw,):
                raise ValueError("registration conflict")


if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=rw",uri=True,timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id glob 'D.spyterm1.*' group by status").fetchall())
