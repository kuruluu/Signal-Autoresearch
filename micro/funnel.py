"""Read-only counts by unit. Never pool forecasts, interpretations, and replay tasks."""
from collections import Counter
from pathlib import Path
import sqlite3
import json

def summarize(db):
    completed,partial=db.execute("""select coalesce(sum(done=total),0),coalesce(sum(done>0 and done<total),0)
        from (select count(*) total,sum(status='done') done from tasks where id like 'H%'
              group by json_extract(packet,'$.cycle'))""").fetchone()
    attempts=Counter()
    for status,n in db.execute("""select json_extract(proposal,'$.status'),count(*) from attempts
            where json_extract(proposal,'$.interpretation') is not null group by 1"""):
        attempts[status]=n
    blocked=Counter()
    for stage,reason in db.execute("""select s.stage,json_extract(t.result,'$.reopen')
          from tasks t join stages s using(id) where t.status='done' and json_extract(t.result,'$.status')='blocked'"""):
        blocked["no sector operator" if (reason or "").startswith("No matching operator") else stage+" other"]+=1
    spy=Counter()
    for state,packet,result in db.execute("select status,packet,result from tasks where id like 'S1.%'"):
        spy[state]+=1
        if state!="done":
            continue
        names=json.loads(packet)["names"]
        m=json.loads(result)["metrics"]
        pair=len(names)==2
        if pair and set(m["gain_over_each"])!=set(names):
            raise ValueError("missing SPY component comparison")
        both=min(m["halves"])>0
        adds=not pair or min(m["gain_over_each"].values())>0
        spy["pairs" if pair else "singles"]+=1
        spy["positive_pooled"]+=int(m["improvement"]>0)
        spy["positive_halves"]+=int(both)
        spy["pairs_beating_both"]+=int(pair and adds)
        spy["exploratory_pass"]+=int(both and adds)
    verified=Counter()
    for trial,status,raw in db.execute("""select e.id,e.status,e.result from experiments e
        where e.result is not null and e.status!='verification' and exists
        (select 1 from tasks t join stages s using(id) where s.stage='verify' and t.status='done'
          and json_extract(t.packet,'$.trial')=e.id)"""):
        r=json.loads(raw)
        if trial.startswith("risk."):
            verified["risk"]+=1
            verified["risk_joint_pass"]+=int(r["forecast_screen"] and r["portfolio_screen"])
        else:
            verified["sector"]+=1
            verified["sector_primary_pass"]+=int(status=="promising")
    waiting=dict(db.execute("""select s.stage,count(*) from tasks t join stages s using(id)
                where t.status='queued' group by s.stage"""))
    return dict(complete_history_cycles=completed,partial_history_cycles=partial,
                interpretations_by_disposition=dict(attempts),blocked_tasks=dict(blocked),
                spy_trials=dict(spy),verified_trials=dict(verified),queued_stages=waiting)

if __name__=="__main__":
    db=sqlite3.connect((Path(__file__).resolve().parent/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    db.execute("begin")
    print(json.dumps(summarize(db),indent=2))
