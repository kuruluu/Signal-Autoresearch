"""Queue bounded Nemotron design reviews of stock range risk."""
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = {
    "sector":"Design a leave-one-sector-out test of range versus controls, with exact rejection criterion.",
    "stress":"Test whether SPY stress weeks alone drive alert precision. Only lagged volatility is available.",
    "concentration":"Measure dependence on repeated names using a stock-cluster diagnostic.",
    "direction":"Separate upside and downside components of large absolute moves without selecting sign.",
    "price":"Control for price level and tick size as confounders in the daily high-low ratio.",
    "transfer":"Specify a synchronized ETF transfer test versus a trailing risk comparator."
}


def register(db):
    parent = "range_alert_result.json"
    report = json.loads((HERE / parent).read_bytes())
    if report["passes"] != [True,False]:
        raise ValueError("screen drift")
    evidence = {k:[round(x[0],5) for x in report[k]["rates"][1:4]] for k in ("development","q4")}
    with db:
        for name, question in QUESTIONS.items():
            task = "D.range1." + name
            packet = dict(role=question,parent=parent,evidence=evidence,
                          definition="US stocks within sector. Mean squared log high/low over 21 sessions. Precision for >=5% absolute move among top fifth. Evidence order controls, direct range, augmented.",
                          limitation="Reused 2023. Decide 20:00 ET t. t+1 to t+6 open. Specify control and rejection rule. No orders or promotion.")
            raw = json.dumps(packet, sort_keys=True, allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,20,?)", (task, raw))
            if db.execute("select packet from tasks where id=?", (task,)).fetchone()[0] != raw:
                raise ValueError("existing registration differs")


if __name__ == "__main__":
    db = sqlite3.connect((HERE / "state/lab.db").as_uri() + "?mode=rw", uri=True, timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id like 'D.range1.%' group by status").fetchall())
