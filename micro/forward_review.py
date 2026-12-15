"""Produce unsigned, non-binding research review material. Never freeze a trial."""
import json
import sqlite3
from datetime import datetime,timezone
from pathlib import Path
import forward
import paired_ridge
import reassess
import translation

HERE=Path(__file__).resolve().parent
FIRST="2027-02-01"


def prepare(check):
    check()
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    db.execute("begin")
    opens,cutoffs,warmup=forward.forward_calendar.schedule(FIRST)
    if opens[0]<=datetime.now(timezone.utc).timestamp():
        raise ValueError("review window expired")
    summary=dict(status="unsigned",first=FIRST,warmup=warmup,
                 last=datetime.fromtimestamp(opens[-1],timezone.utc).date().isoformat(),
                 calendar_digest=forward.digest(list(opens)),dates=len(cutoffs),trials=[])
    packets=[]
    for trial,screen in reassess.reports(db).items():
        if screen["quarantine"] or not ({"combination IC","residual ranking"} & set(screen["leads"])):
            continue
        if db.execute("select 1 from forward_v2 where trial=?",(trial,)).fetchone():
            continue
        reg=json.loads(db.execute("select registration from experiments where id=?",(trial,)).fetchone()[0])
        if reg.get("family")=="compose1":
            continue
        check()
        fit=paired_ridge.train(reg) if "combination IC" in screen["leads"] else None
        subject=forward.spec(db,trial,list(opens),fit)
        entry=dict(trial=trial,kind=reg["kind"],mode=subject["mode"],digest=forward.digest(subject))
        packets.append(dict(**entry,subject=subject,registration=reg,screen=screen,
                            review_status="unsigned",caveat="See FORWARD_REVIEW.md before any decision"))
        summary["trials"].append(entry)
    check()
    out=HERE/"state"/"forward_review"
    out.mkdir(exist_ok=True)
    for packet in packets:
        path=out/(packet["digest"]+".json")
        if path.exists():
            if json.loads(path.read_bytes())!=packet:
                raise ValueError("review packet drift")
        else:
            with path.open("x") as file:
                json.dump(packet,file,indent=2,allow_nan=False)
    return summary


if __name__=="__main__":
    print(json.dumps(prepare(translation.idle_check()),indent=2))
