"""Read-only provenance and outcome checks for bounded maximum retries."""
import sqlite3
import json
import advisory_checks as a


def audit(db):
    has_calls=db.execute("select 1 from sqlite_master where type='table' and name='advisory_calls_v1'").fetchone()
    report={}
    for role in a.REPAIRS:
        key="D.maximum_review1."+role
        row=db.execute("select status,packet,result from tasks where id=?",(key,)).fetchone()
        if not row or row[0]!="done":
            report[role]=dict(state=row[0] if row else "missing")
            continue
        packet,r=map(json.loads,row[1:])
        message="Use at most 15 words per field. Return only the requested JSON.\n"+a.prompt(key,packet)
        calls=db.execute("select message_sha,result_sha from advisory_calls_v1 where id=? order by started desc limit 1",(key,)).fetchone() if has_calls else None
        provenance="untracked" if not calls else ("matched" if tuple(calls)==a.fingerprints(message,r) else "mismatch")
        flags=a.issues("maximum",role,r)
        if role=="censoring" and not any(term in (r["hypothesis"]+" "+r["control"]).lower()
                                       for term in ("worst","best","extrem","assign","impute","lower bound")):
            flags.append("no_missing_rank_construction")
        report[role]=dict(state="manual_review" if not flags and provenance=="matched" else "unresolved",
                          provenance=provenance,flags=flags)
    return report


if __name__=="__main__":
    db=sqlite3.connect((a.maximum.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    print(json.dumps(audit(db),indent=2))
