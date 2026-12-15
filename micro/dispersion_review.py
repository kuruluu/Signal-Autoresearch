"""Read-only advisory triage. Keyword coverage never validates a proposal."""
import json
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = {
    "allocation": ("turnover", "placebo", "15"),
    "calibration": ("probab|brier|calibrat", "prevalence|base rate|event rate"),
    "coverage": ("precision", "coverage|frequency|alert rate", "persist|trailing"),
    "concentration": ("three|3", "tracking|deviat", "equal"),
    "overlap": ("holdings|overlap|shared", "group|panel|universe"),
    "stress": ("spy", "volatil|variance", "lag|prior|trailing")
}


def review(role, result):
    text = " ".join(result.values()).lower()
    missing = [token for token in RULES[role] if not re.search(token,text)]
    if "same" in text and "week" in text and role == "calibration":
        missing.append("same-week support unavailable on five-session grid")
    return dict(status="needs_revision" if missing else "manual_review", flags=missing)


if __name__ == "__main__":
    assert review("calibration",dict(control="matched same calendar week"))["status"] == "needs_revision"
    assert review("calibration",dict(control="Brier vs prevalence"))["status"] == "manual_review"
    db = sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    for role in RULES:
        status,raw = db.execute("select status,result from tasks where id=?",
                                ("D.dispersion1."+role,)).fetchone()
        print(role,review(role,json.loads(raw)) if status=="done" else status)
