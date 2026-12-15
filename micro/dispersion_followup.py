"""Queue bounded Nemotron design reviews of ETF dispersion forecasts."""
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUESTIONS = {
    "concentration": "Test whether alerts predict larger tracking errors for a predetermined three-ETF subset versus its equal-weight universe.",
    "coverage": "Compare warning precision and missed events versus simple persistence at matched coverage using only past data.",
    "allocation": "Design an exposure-neutral reduction of active weights on alerts. Include a turnover-matched placebo and 15bp each way.",
    "overlap": "Distinguish persistent common holdings from genuinely independent evidence between the two groups.",
    "stress": "Assess whether dispersion warnings only identify broad crashes using a prior SPY volatility control.",
    "calibration": "Design a chronological calibration test for warning probabilities with a rolling historical prevalence comparator."
}


def register(db):
    parent = "dispersion_baseline_result.json"
    report = json.loads((HERE / parent).read_bytes())
    evidence = {}
    for key, r in report.items():
        if not r["tests"]["full_vs_spy"]["passes"] or r["tests"]["own_vs_trailing"]["passes"]:
            raise ValueError("review changed result")
        evidence[key] = {k:r[k] for k in ("alerts","hits","events","n","mse")}
    with db:
        for name, question in QUESTIONS.items():
            task = "D.dispersion1." + name
            packet = dict(parent=parent, role=question, evidence=evidence,
                          definition="Nine ETFs per group. Forecast next five sessions log mean cross-sectional daily variance from trailing 5/20 dispersion and SPY variance by expanding OLS. Alert above training 75th percentile. t+1 open through t+6 open.",
                          limitation="Reused 2019-23. Beats SPY-only, own-only model inconclusive vs trailing 20. State exact control, timing and rejection rule. No orders or promotion.")
            raw = json.dumps(packet, sort_keys=True, allow_nan=False)
            db.execute("insert or ignore into tasks(id,priority,packet) values(?,20,?)", (task, raw))
            if db.execute("select packet from tasks where id=?", (task,)).fetchone()[0] != raw:
                raise ValueError("existing registration differs")


if __name__ == "__main__":
    db = sqlite3.connect((HERE / "state/lab.db").as_uri() + "?mode=rw", uri=True, timeout=15)
    register(db)
    register(db)
    print(db.execute("select status,count(*) from tasks where id like 'D.dispersion1.%' group by status").fetchall())
