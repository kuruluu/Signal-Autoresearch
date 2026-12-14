"""Compare the dashboard to independent task counts on an isolated ledger."""
from collections import defaultdict
import contextlib
import io
import json
import sqlite3
from unittest.mock import patch
import lab
import funnel

def run():
    db=sqlite3.connect(":memory:")
    db.row_factory=sqlite3.Row
    lab.db.backup(db)
    packets=defaultdict(list)
    spy=[]
    for k,s,raw,r in db.execute("select id,status,packet,result from tasks"):
        if k.startswith("H"):
            packets[json.loads(raw)["cycle"]].append(s=="done")
        elif k.startswith("S1.") and s=="done":
            spy.append(json.loads(r)["metrics"])
    summary=funnel.summarize(db)
    assert summary["complete_history_cycles"]==sum(map(all,packets.values()))
    assert summary["partial_history_cycles"]==sum(any(v) and not all(v) for v in packets.values())
    assert summary["spy_trials"]["done"]==len(spy)
    assert summary["spy_trials"]["exploratory_pass"]==sum(
        all(x>0 for x in m["halves"]+list(m.get("gain_over_each",{}).values())) for m in spy)
    reports={}
    with patch.object(lab,"db",db),patch.object(lab,"save",lambda k,v:reports.update({k:v})),contextlib.redirect_stdout(io.StringIO()):
        lab.report()
    for key in ("CODEX_HANDOFF.txt","RESEARCH_HANDOFF.txt","dashboard.html"):
        assert "spy trials" in reports[key] and "verified trials" in reports[key]
    db.execute("update tasks set status='running' where id=(select id from stages where stage='verify' and id like 'N.sector-%' limit 1)")
    assert funnel.summarize(db)["verified_trials"]["sector"]==summary["verified_trials"]["sector"]-1
    print("Packet, SPY, replay status and all three handoff projections passed")

if __name__=="__main__":
    run()
