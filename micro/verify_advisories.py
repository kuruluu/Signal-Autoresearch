"""Read-only provenance and outcome checks for bounded diagnostic requests."""
import sqlite3
import json
import advisory_checks as a


def audit(db,family="maximum",retry=True):
    has_calls=db.execute("select 1 from sqlite_master where type='table' and name='advisory_calls_v1'").fetchone()
    report={}
    for role in (a.REPAIRS if family=="maximum" else a.FAMILIES[family]):
        key="D."+family+("_review1." if retry else "1.")+role
        row=db.execute("select status,packet,result from tasks where id=?",(key,)).fetchone()
        if not row or row[0]!="done":
            report[role]=dict(state=row[0] if row else "missing")
            continue
        packet,r=map(json.loads,row[1:])
        message="Use at most 15 words per field. Return only the requested JSON.\n"+a.prompt(key,packet)
        calls=db.execute("select message_sha,result_sha from advisory_calls_v1 where id=? order by started desc limit 1",(key,)).fetchone() if has_calls else None
        provenance="untracked" if not calls else ("matched" if tuple(calls)==a.fingerprints(message,r) else "mismatch")
        flags=a.issues(family,role,r)
        if family in a.DIAGNOSTICS:
            parent="D."+family+"1."+role
            if (retry and packet!=a.retry_packet(family,role,parent)) or (
                    not retry and packet.get("role")!=a.FAMILIES[family][role]):
                flags.append("registration_conflict")
            if not retry and calls and provenance=="mismatch":
                old="Design one distinct falsifiable micro-signal using this parent. Include timing, control and required data. No code. "+str(packet)
                prefix="Use at most 15 words per field. Return only the requested JSON.\n"
                if tuple(calls)==a.fingerprints(prefix+old,r):
                    provenance="legacy_generic"
        if family=="maximum" and role=="censoring" and not any(term in (r["hypothesis"]+" "+r["control"]).lower()
                                       for term in ("worst","best","extrem","assign","impute","lower bound")):
            flags.append("no_missing_rank_construction")
        report[role]=dict(state="manual_review" if not flags and provenance=="matched" else "unresolved",
                          provenance=provenance,flags=flags)
    return report


if __name__=="__main__":
    db=sqlite3.connect((a.maximum.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    with db:
        db.execute("begin")
        print(json.dumps({"maximum":audit(db),**{
            f:{"primary":audit(db,f,False),"retry":audit(db,f)} for f in a.DIAGNOSTICS
        }},indent=2))
