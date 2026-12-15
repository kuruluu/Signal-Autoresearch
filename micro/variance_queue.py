"""Bounded local diagnostics for paired ETF variance losses."""
import json
import sqlite3
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTIONS={
    "common":"Separate date-wide forecast errors from cross-fund deviations using an exact squared-error identity.",
    "influence":"Measure dependence on the strongest dates without changing the original sample or p values.",
    "transfer":"Define a style ETF transfer with identical horizons, baselines and shared market controls."
}


def register(db):
    parent="sector_variance_result.json"
    data=json.loads((HERE/parent).read_bytes())
    assert set(data)=={"own","spy_given_own","both"} and not any(v["passes"] for v in data.values())
    with db:
        for role,question in QUESTIONS.items():
            key="D.variance1."+role
            packet=dict(role=question,parent=parent,
                        definition="Nine sector ETFs, log variance forecasts. Five daily returns from next open. Positive descriptive gains only.",
                        limitation="No trades. Use 20:00 ET information. Give a numerical rejection criterion in control.",
                        evidence={k:round(v["gain"],6) for k,v in data.items()})
            raw=json.dumps(packet,sort_keys=True,allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,22,?)",(key,raw))
            if db.execute("select packet from tasks where id=?",(key,)).fetchone()!=(raw,):
                raise ValueError("registration conflict")


if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=rw",uri=True,timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id glob 'D.variance1.*' group by status").fetchall())
