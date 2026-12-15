"""Queue bounded Nemotron design reviews of paired quote evidence."""
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = {
    "depth": "Test paired minimum displayed depth at both sides, controlling tick size and ETF price. Specify rejection.",
    "missing": "Bound selection bias from stale or invalid quotes without assuming random missingness.",
    "ticks": "Separate one-cent tick floor from genuine quoted spread narrowing using a within-name control.",
    "stability": "Distinguish persistent changes from one momentary quote using only the same ten-second windows.",
    "quarter": "Design a quarterly versus other-month interaction with a matched weekday control.",
    "holiday": "Design a holiday displacement falsification. Never treat a market holiday as a zero-volume observation."
}


def register(db):
    parent = "friday_quotes_result.json"
    report = json.loads((HERE / parent).read_bytes())
    evidence = {k:dict(n=r["valid"],saving_bp=r["savings"][0]) for k,r in report.items()}
    if set(evidence) != {"09:35","15:55"}:
        raise ValueError("incomplete quote test")
    with db:
        for name, question in QUESTIONS.items():
            task = "D.friday1." + name
            packet = dict(role=question, parent=parent, evidence=evidence,
                          definition="Nine US sector ETFs. Third Friday vs Friday seven days earlier. SIP quotes last ten seconds before 09:35 and 15:55 ET. Saving equals prior minus third quoted half spread.",
                          limitation="Reused 2019-23. No fill inference. Include exact control and rejection criterion. No orders or promotion.")
            raw = json.dumps(packet, sort_keys=True, allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,20,?)", (task, raw))
            if db.execute("select packet from tasks where id=?", (task,)).fetchone()[0] != raw:
                raise ValueError("existing registration differs")


if __name__ == "__main__":
    db = sqlite3.connect((HERE / "state/lab.db").as_uri() + "?mode=rw", uri=True, timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id like 'D.friday1.%' group by status").fetchall())
