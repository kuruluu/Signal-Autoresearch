"""Bounded topic triage for registered advisory families. Never approves a signal."""
import hashlib
import json
import re
import maximum_review as maximum
import range_followup as ranges
import variance_queue
import spy_complement_queue
import spy_term_queue

RULES={
    "sector":("sector","omit|remov|drop|exclud|leave|withhold"),
    "stress":("spy","stress|volatil"),
    "concentration":("stock|ticker|name|issuer","cluster|repeat|concentrat"),
    "direction":("upside|positive|gain","downside|negative|loss"),
    "price":("price","tick"),
    "transfer":("etf","trailing|lagged|historical|rolling")
}
FAMILIES={"maximum":maximum.QUESTIONS,"range":ranges.QUESTIONS}
DIAGNOSTICS={
    "variance":(variance_queue.QUESTIONS,{
        "common":("mean|average","deviation|dispersion|within","squar|mse","=|plus|sum"),
        "influence":("date|session","share|contribut|concentrat|influence","top|largest|strongest"),
        "transfer":("style|value|growth","spy|market","baseline|benchmark")}),
    "spycomp":(spy_complement_queue.QUESTIONS,{
        "gap":("cash|dividend","open","close","[+=]"),
        "down":("downside|negative","placebo|shuffle|permut|random"),
        "activity":("volume","weekday|holiday|friday|monday|calendar|half.day|month.end"),
        "timing":("open","exit|matur|purge|overlap|embargo"),
        "redundancy":("vif|inflation|condition number|singular|correlation","range"),
        "power":("power|68%","uncertain|inconclusive|false negative|type ii|miss")}),
    "spyterm":(spy_term_queue.QUESTIONS,{
        "timing":("vix|vxv","holiday|missing","lag|prior|timestamp|publication"),
        "dependence":("null|false positive","persist|autocor|block|ar[(]","simulat|bootstrap|resampl"),
        "transfer":("spread|slippage|impact","quote|midpoint|arrival|nbbo|vwap")})
}
FAMILIES.update({k:v[0] for k,v in DIAGNOSTICS.items()})


def record_call(db,key,started,wire_text,parsed):
    """Fingerprint the actual post-budget message and response without storing text."""
    db.execute("""create table if not exists advisory_calls_v1(
        id text, started real, message_sha text, result_sha text,
        primary key(id,started))""")
    db.execute("insert into advisory_calls_v1 values(?,?,?,?)",
               (key,started,*fingerprints(wire_text,parsed)))


def fingerprints(message,parsed):
    return tuple(hashlib.sha256(s.encode()).hexdigest() for s in
                 (message,json.dumps(parsed,sort_keys=True,allow_nan=False)))


def identify(key):
    for family,questions in FAMILIES.items():
        for retry in (False,True):
            prefix="D."+family+("_review1." if retry else "1.")
            if key.startswith(prefix) and key[len(prefix):] in questions:
                return family,key[len(prefix):],retry


def prompt(key,packet):
    match=identify(key)
    if not match:
        return None
    family,role,retry=match
    if family in DIAGNOSTICS:
        return ("Answer the methods question directly. "+FAMILIES[family][role]+
                " Put the answer or formula in hypothesis. Name a concrete rejection rule in control. "
                "State information cutoff in timing and inputs in data. No trade suggestions. "+
                packet["definition"])
    if retry and family=="maximum" and role in REPAIRS:
        return REPAIRS[role]+" Use 20:00 ET prior information. State a rejection rule. No trades."
    target=maximum.TARGETS[role][1] if family=="maximum" else "large move alert precision"
    return ("Answer this exact diagnostic. Target: "+target+". "+FAMILIES[family][role]+
            " Hypothesis must name the target. Control must state when to reject. "
            "No orders or directional predictions. "+packet["limitation"]+" "+packet["definition"])


REPAIRS={
    "gap":"Compare maximum-day overnight and intraday components as predictors of absolute five-session moves. Specify a volatility baseline and reject on held-out error.",
    "censoring":"Give worst and best ranks for missing outcomes within a sector. Reject if the lower bound on downside rank improvement is nonpositive.",
    "downside":"State a falsifiable prediction about whether negative extreme size increases five-session loss magnitude beyond prior downside and volatility."
}


def issues(family,role,r):
    fields=("hypothesis","control","data","timing")
    if not all(isinstance(r.get(k),str) and r[k].strip() for k in fields):
        return ["missing_fields"]
    text=" ".join(r[k].lower() for k in fields)
    flags=[]
    if family=="maximum":
        h=r["hypothesis"].lower()
        control=r["control"].lower()
        if role in REPAIRS and not re.sub(r"^target:\s*"+re.escape(maximum.TARGETS[role][1])+r"\.?\s*", "",h.strip()):
            flags.append("label_only")
        if role=="gap" and not re.search("absolute|magnitude|unsigned|variance|volatility|squared",h):
            flags.append("missing_unsigned_outcome")
        if role=="censoring" and not re.search("bound|worst|best|unknown|missing|censor|unobserved",control):
            flags.append("unrelated_censoring_control")
        label=maximum.status(role,r)
        if label!="manual_review":
            flags.append(label)
        if role=="asymmetry" and not (re.search("positive|upside|gain",text) and re.search("negative|downside|loss",text)):
            flags.append("missing_side")
    elif family in DIAGNOSTICS:
        answer=(r["hypothesis"]+" "+r["control"]).lower()
        if not all(re.search(p,answer) for p in DIAGNOSTICS[family][1][role]):
            flags.append("missing_diagnostic")
    elif not all(re.search(pattern,text) for pattern in RULES[role]):
        flags.append("missing_design_terms")
    if not re.search(r"reject|fail|discard|abandon|falsif|[<>]",r["control"].lower()):
        flags.append("missing_rejection_rule")
    return flags


def retry_packet(family,role,key):
    question=FAMILIES[family][role]
    if family in DIAGNOSTICS:
        return dict(role=question,parent=key,definition={
            "variance":"Five-session ETF log variance forecast errors on common dates.",
            "spycomp":"SPY five-session variance with range and return controls.",
            "spyterm":"Prior-session VIX3M/VIX failed SPY directional prediction."
        }[family],limitation="End 2023. Methods only. Include a rejection criterion.")
    if family=="maximum":
        return dict(role="Hypothesis must explicitly name "+maximum.TARGETS[role][1]+". "+question,
                    definition="Risk or activity only. Do not predict return direction. Use a feasible statistical control.",
                    parent=key,limitation="Prior-only 20:00 ET. State a rejection rule. No trades.")
    return dict(parent=key,role=question,definition="21-day squared log high/low. Top fifth alerts for >=5% absolute moves.",
                limitation="20:00 ET decision, t+1 to t+6 open. State rejection criterion.")


def inspect(db,key,packet,r):
    match=identify(key)
    if not match:
        return
    family,role,retry=match
    parent="D."+family+"1."+role
    if (retry and packet!=retry_packet(family,role,parent)) or (
            not retry and packet.get("role")!=FAMILIES[family][role]):
        return "registration_conflict"
    flags=issues(family,role,r)
    digest=hashlib.sha256(json.dumps([packet,r],sort_keys=True).encode()).hexdigest()
    state="manual_review"
    if flags:
        state="unresolved" if retry else "flagged"
    db.execute("""create table if not exists advisory_checks_v1(
        id text primary key, digest text, state text, flags text)""")
    db.execute("insert or ignore into advisory_checks_v1 values(?,?,?,?)",
               (key,digest,state,json.dumps(flags)))
    prior=db.execute("select digest from advisory_checks_v1 where id=?",(key,)).fetchone()
    if prior[0]!=digest:
        return "evidence_conflict"
    if family=="maximum" and role in REPAIRS:
        db.execute("""create table if not exists advisory_checks_v2(
            id text primary key, digest text, state text, flags text)""")
        db.execute("insert or ignore into advisory_checks_v2 values(?,?,?,?)",
                   (key,digest,state,json.dumps(flags)))
    if flags and not retry:
        task="D."+family+"_review1."+role
        raw=json.dumps(retry_packet(family,role,key),sort_keys=True)
        db.execute("insert or ignore into tasks(id,priority,packet) values(?,19,?)",(task,raw))
        if db.execute("select packet from tasks where id=?",(task,)).fetchone()[0]!=raw:
            return "retry_conflict"
    return state


def backfill(db):
    rows=db.execute("""select id,packet,result from tasks where status='done'
          and id glob 'D.*' order by finished""").fetchall()
    return {key:inspect(db,key,json.loads(p),json.loads(r)) for key,p,r in rows if identify(key)}
