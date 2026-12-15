"""Queue bounded Nemotron design reviews of a selected SPY result."""
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = {
    "cluster": "Assess dependence on crash clusters with a leave-one-episode-out diagnostic.",
    "placebo": "Design a within-year timing placebo preserving signal clustering and settlement.",
    "volatility": "Distinguish prior volatility exposure from reversal using strictly lagged controls.",
    "delay": "Test sensitivity to a one-session execution delay without selecting the better entry.",
    "transfer": "Design a joint sector ETF transfer test accounting for shared market shocks.",
    "asymmetry": "Separate a long selloff effect from poor returns after rallies using an unconditional reference."
}


def register(db):
    parent = "selloff_book_result.json"
    report = json.loads((HERE / parent).read_bytes())
    book = report["books"]["15"]["selloff"]
    if report["events"] != 134 or book["matches"] != 69:
        raise ValueError("review evidence changed")
    with db:
        for name, question in QUESTIONS.items():
            task = "D.selloff1." + name
            packet = dict(parent=parent, role=question, evidence=book,
                          definition="SPY session open to close <= -1%, decision 20:00 ET. Buy next open below 102% prior close, exit five sessions later. One position, whole shares, T+2 settlement, 15bp each side.",
                          limitation="Reused 2019-2023, selected secondary horizon. Diagnostic only. State a falsifiable mechanism, exact control and rejection criterion. No orders or promotion.")
            raw = json.dumps(packet, sort_keys=True, allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,20,?)", (task, raw))
            if db.execute("select packet from tasks where id=?", (task,)).fetchone()[0] != raw:
                raise ValueError("existing registration differs")


if __name__ == "__main__":
    db = sqlite3.connect((HERE / "state/lab.db").as_uri() + "?mode=rw", uri=True, timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id like 'D.selloff1.%' group by status").fetchall())
