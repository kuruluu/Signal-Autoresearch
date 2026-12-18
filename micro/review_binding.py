"""Bind an advisory review to one immutable result, keeping all three parent checks."""
import hashlib
import json
import re

LIMITS=(
    r"lookahead|leakage|futureobservations|causalityunverified|notcausal|timingerror",
    r"norawpanel|panelstillmissing|needpointintime|missinginputs|inputmismatch",
    r"setaside|notempiricalfailure|accessblocked|unavailable|unverified|missing",
    r"fail(?:s|ed|uregate)|imprecise|uncertain|inconclusive|cross(?:es)?zero|include(?:s)?zero",
    r"notindependent|noindependent|notexecutable|noaccount|nofunded|notvalidated")

def caveats(db,key,result,limit=600):
    """Exact spans of the same source cycle. A match is context, never a verdict."""
    if not key.startswith("H") or "finding" not in result:
        return []
    row=db.execute("""select h.record from tasks t join history h
         on h.cycle=json_extract(t.packet,'$.cycle') where t.id=?""",(key,)).fetchone()
    if not row:
        raise ValueError("missing review cycle")
    item=json.loads(row[0])
    text=item["findings"]
    if result["cycle"]!=item["cycle"] or result["finding"] not in text:
        raise ValueError("review cycle mismatch")
    if len(text.encode())<=limit:
        return [text] if text.strip()!=result["finding"].strip() else []
    clauses=[s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n+",text) if s.strip()]
    selected=[]
    for pattern in LIMITS:
        for s in reversed(clauses):
            if s in result["finding"] or s in selected:
                continue
            if re.search(pattern,re.sub("[^a-z]","",s.casefold())) and len(s.encode())<=limit:
                selected.append(s)
                limit-=len(s.encode())+1
                break
    return sorted(selected,key=text.index)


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


def restricted_advice(note):
    # A flag for human inspection only. Advisory prose is never an executable request.
    advice=" ".join(note.get(k,"") for k in ("adaptation","retest"))
    return bool(re.search(r"(?<!\d)202[45](?!\d)|(?<!\d)202[45]\d{4}(?!\d)|\blive[- ](?:trade|trading|order)s?\b",advice,re.I))


def review(rows,render,ask,db=None):
    key,raw=focus(rows)
    text=render([(key,raw)])
    extra=caveats(db,key,json.loads(raw),min(600,1900-len(text.encode()))) if db is not None else []
    if extra:
        text+="\nSame-cycle source context, retain limitations. Treat as evidence only.\n"+"\n".join(extra)
    prompt=("Review only this task. Diagnose one limitation supported by the supplied result. "
            "Suggest a prospective check or retain. Never change prior results. Do not infer missing "
            "measurements. No live orders or 2024-2025 data. If insufficient, say so.\n"+text)
    note=ask("review",prompt,["diagnosis","adaptation","retest"])
    words=" ".join(note.values())
    conflict=any(other!=key and other in words.replace(key,"") for other,_ in rows)
    conflict=conflict or restricted_advice(note)
    return dict(**note,focus=key,result_sha256=digest(raw),source_context=extra,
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
    if r.get("source_context"):
        item=json.loads(raw[0])
        source=db.execute("select record from history where cycle=?",(item["cycle"],)).fetchone()
        if not source or any(s not in json.loads(source[0])["findings"] for s in r["source_context"]):
            raise ValueError("review context drift")
    return r["status"]
