"""Bounded, idempotent diagnostic design requests after the transfer audit."""
import json
import sqlite3
from pathlib import Path

HERE=Path(__file__).resolve().parent
QUESTIONS={
    "cost":"Distinguish fee savings from path dependence using the same orders and separate cost-sensitive replays.",
    "timing":"Test timing dependence using both ten-session refresh phases without choosing the better offset.",
    "exposure":"Separate sector or size exposure changes from cash exposure. Use lagged data only.",
    "concentration":"Test whether a few five-session periods explain the net advantage. Preserve all dates.",
    "mechanical":"Design a placebo for buffered rank changes using a fixed shift of prior scores, without future information.",
    "calibration":"Distinguish absolute error calibration from within-date ranking of subsequent move magnitude."
}


def register(db):
    report=json.loads((HERE/"interaction_transfer_result.json").read_bytes())
    if set(k for k,r in report.items() if r["economic"])!={"large_trades"}:
        raise ValueError("review selection changed")
    key="N.activity2.large_trades.interaction"
    r=report["large_trades"]
    old=json.loads(db.execute("select result from tasks where id=? and status='done'",(key,)).fetchone()[0])
    if r["sector"]["books"]!=old["books"] or r["predictive"]:
        raise ValueError("evidence mismatch")
    facts={s:dict(mse_reduction=r[s]["gain"]["mean"],cagr_gap=r[s]["net_gap"]) for s in ("sector","style")}
    with db:
        for name,question in QUESTIONS.items():
            task="D.execution3."+name
            packet=dict(parent=key,definition="Large average trade size proxy max(log volume surprise minus log count surprise,0) multiplied by log volume surprise. Target absolute t+1 open to t+6 open total return. Lower forecast earns larger allocation.",
                        role=question,limitation="Diagnostic only. 20:00 ET decision. 15bp per side buffered ranks. Reused dates. State a falsifiable mechanism, exact control and rejection criterion. No directional claim, orders or promotion.",
                        evidence=facts)
            raw=json.dumps(packet,sort_keys=True,allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,20,?)",(task,raw))
            if db.execute("select packet from tasks where id=?",(task,)).fetchone()[0]!=raw:
                raise ValueError("existing registration differs")


if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=rw",uri=True,timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id like 'D.execution3.%' group by status").fetchall())
