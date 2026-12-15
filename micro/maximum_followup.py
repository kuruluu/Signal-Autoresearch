"""Queue bounded Nemotron design reviews of stock extreme returns."""
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = {
    "downside":"Design a five-session downside magnitude test controlling for trailing downside and volatility.",
    "asymmetry":"Compare positive and negative extreme shocks for absolute moves, controlling for volatility.",
    "turnover":"Test whether high abnormal turnover on the maximum day adds downside information beyond MAX.",
    "gap":"Separate a maximum-day opening gap from its intraday return without using later prices.",
    "liquidity":"Predict next-session trading activity conditional on prior activity and same-day absolute return.",
    "censoring":"Bound unknown outcomes in a within-sector downside rank experiment without assuming survival."
}


def register(db):
    parent = "maximum_return_result.json"
    report = json.loads((HERE / parent).read_bytes())
    evidence = {}
    for h, r in report["development"].items():
        if any(r[k]["passes"] for k in ("raw","residual")):
            raise ValueError("review changed result")
        evidence[h] = r["residual"]["bounds"]
    with db:
        for name, question in QUESTIONS.items():
            task = "D.maximum1." + name
            packet = dict(role=question, parent=parent, evidence=evidence,
                          definition="US liquid stocks. Largest daily close return in past 21 sessions. Negative MAX failed to predict relative returns. New risk or activity target only.",
                          limitation="Reused 2023. Decision 20:00 ET, earliest next open. Give exact controls and rejection criterion. No sign reversal, orders or promotion.")
            raw = json.dumps(packet, sort_keys=True, allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,20,?)", (task, raw))
            if db.execute("select packet from tasks where id=?", (task,)).fetchone()[0] != raw:
                raise ValueError("existing registration differs")


if __name__ == "__main__":
    db = sqlite3.connect((HERE / "state/lab.db").as_uri() + "?mode=rw", uri=True, timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id like 'D.maximum1.%' group by status").fetchall())
