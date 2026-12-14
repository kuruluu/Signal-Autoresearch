"""Bind an advisory review to one immutable result, keeping all three parent checks."""
import hashlib
import json


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def focus(rows):
    def priority(row):
        key,raw=row
        r=json.loads(raw)
        if "discovery" in r or "horizons" in r or "statistics" in r:
            return 0
        if "metrics" in r or "replay" in r:
            return 1
        if "interpretation" in r or "finding" in r:
            return 2
        return 4 if key.startswith("N.check.") else 3
    return min(rows,key=priority)


def review(rows,render,ask):
    key,raw=focus(rows)
    text=render([(key,raw)])
    prompt=("Review only this task. Diagnose one limitation supported by the supplied result. "
            "Suggest a prospective check or retain. Never change prior results. Do not infer missing "
            "measurements. If insufficient, say so.\n"+text)
    note=ask("review",prompt,["diagnosis","adaptation","retest"])
    words=" ".join(note.values())
    conflict=any(other!=key and other in words.replace(key,"") for other,_ in rows)
    return dict(**note,focus=key,result_sha256=digest(raw),
                rendered_sha256=digest(text),status="quarantined" if conflict else "advisory")


def audit(db,n,parents):
    row=db.execute("select * from reviews where n=?",(n,)).fetchone()
    if not row:
        return "legacy"
    r=json.loads(row[1])
    if "result_sha256" not in r:
        return "legacy"
    if r["tasks"]!=parents or r["focus"] not in parents:
        raise ValueError("review parent mismatch")
    raw=db.execute("select result from tasks where id=? and status='done'",(r["focus"],)).fetchone()
    if not raw or digest(raw[0])!=r["result_sha256"]:
        raise ValueError("review evidence drift")
    return r["status"]
