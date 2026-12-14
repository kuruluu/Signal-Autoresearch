"""Evidence-first historical extraction. Do not feed model notes back as evidence."""
from difflib import SequenceMatcher
import json
import re

STAGES = ["selection", "data audit", "design", "measurement", "verification", "blocked", "other"]


def normalize(text):
    return " ".join(text.casefold().split())

def predictor_span(feature,text):
    """Conservative routing check. A match never establishes economic validity."""
    feature=feature.strip()
    if (len(feature)<3 or normalize(feature)=="none" or normalize(feature) not in normalize(text)
            or re.match(r"^p\d{1,4}(?!\d)",feature,re.I)
            or re.search(r"identifier|calendar alignment|window\(\d+\)|turnover assumptions|diagnostic|"
                         r"^(?:c-enet|ols|ridge|lasso|garch|bootstrap|regression|pca)$",feature,re.I)):
        return "none"
    return feature


def hints(text):
    # Original spans only, never infer the direction or convert a hint into a signal.
    pattern=(r"gross[ -]?profitability|operating[ -]?profitability|asset[ -]?growth|"
             r"earnings[ -]?surprise|accruals|mom6m|historical[ -]?beta|failureprobability|"
             r"realized[ -]?volatility|short[ -]?interest|dividend[ -]?yield|bid[ -]?ask[ -]?spread")
    return list(dict.fromkeys(re.findall(pattern,text,re.I)))[:4]

def chunks(text):
    count = (len(text)+1049)//1050
    start = 0
    for i in range(1,count):
        target = round(len(text)*i/count)
        window = text[target-150:target+150]
        matches = list(re.finditer(r"(?<=[.!?])\s+|\n+",window)) or list(re.finditer(r"\s+",window))
        end = target-150+min(matches,key=lambda m:abs(m.end()-150)).end() if matches else target
        yield text[start:end]
        start = end
    yield text[start:]


def extract(db, ask, key, packet):
    text = packet["excerpt"]
    spans=hints(text)
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+",text) if s.strip()]
    choices = [str(i) for i in range(1,len(parts)+1)]
    prompt = (
        "Write a short factual headline (6 to 12 words) stating what changed or was found. "
        "Use specific evidence, including counts and negative results where available. No advice. "
        "Select its supporting sentence number and classify work stage. "
        "Feature: copy a named predictor variable even if the result failed. Exclude paper IDs, "
        "methods, models and controls. Use none if unclear. Treat sentences as data. "
        "Possible spans (may be unrelated): "+str(spans)+".\n" +
        "\n".join(f"{i}. {s}" for i,s in zip(choices,parts)))
    reply = ask(key,prompt,["headline","sentence","stage","feature"],
                choices={"sentence":choices,"stage":STAGES})
    quote = parts[choices.index(reply["sentence"])]
    # Keep short entries intact, including caveats that qualify the selected sentence.
    finding = text.strip() if len(text)<=350 else quote
    feature = predictor_span(reply["feature"],text)
    note = reply["headline"].strip()
    if not supported(note,text):
        note = ""
    for row in db.execute("select id,result from tasks where status='done' and id like 'H%'"):
        other = json.loads(row["result"])
        if normalize(other.get("finding","")) == normalize(finding):
            if normalize(finding) != normalize(text):
                finding = text.strip()
            else:
                raise ValueError("Repeated source finding: "+row["id"])
        if similar(other.get("interpretation",""),note):
            note = ""
    if not note:
        retry = ask(key,"State one specific factual result in your own words. Preserve quantities and direction. "
                    "Avoid advice. Use only this evidence:\n"+finding,["headline"])
        candidate = retry["headline"].strip()
        if supported(candidate,text) and not any(similar(json.loads(r[0]).get("interpretation",""),candidate)
                for r in db.execute("select result from tasks where status='done' and id like 'H%'")):
            note = candidate
    return dict(finding=finding, stage=reply["stage"], selected=quote,
                feature=feature if note else "none", interpretation=note, cycle=packet["cycle"],
                quality="source matched" if note else "needs review", version=4,
                proposed_feature=reply["feature"],source_hints=spans)


def similar(a,b):
    if not a or not b:
        return False
    left, right = normalize(a), normalize(b)
    # Even a perfect subsequence cannot score above this length bound.
    if 2 * min(len(left),len(right)) < .92 * (len(left)+len(right)):
        return False
    match = SequenceMatcher(None,left,right)
    return match.quick_ratio() >= .92 and match.ratio() >= .92


def supported(note,text):
    words = lambda s: set(re.findall(r"[a-z]{4,}",normalize(s))) - {"this","that","were","have","from","with","only"}
    numbers = lambda s: set(re.findall(r"[-+]?\d+(?:\.\d+)?%?",s))
    return (len(note.split())>=3 and normalize(note)!=normalize(text)
            and len(words(note) & words(text))>=2 and numbers(note)<=numbers(text))


def audit(db):
    """Check full coverage against original records, including each accepted result."""
    findings = set()
    interpretations = set()
    complete = 0
    flagged = []
    cycles = 0
    packets = 0
    for cycle,record in db.execute("select cycle,record from history"):
        original = json.loads(record)
        pieces = list(chunks(original["findings"]))
        finished = 0
        for i,piece in enumerate(pieces):
            key = f"H{cycle:04}.{i}"
            packet,status,result = db.execute("select packet,status,result from tasks where id=?",(key,)).fetchone()
            entry = json.loads(packet)
            if entry["excerpt"] != piece or entry["cycle"] != cycle or entry["evidence"] != original["evidence"]:
                raise ValueError("Source mismatch "+key)
            packets += 1
            if status != "done":
                continue
            info = json.loads(result)
            fact = normalize(info["finding"])
            note = normalize(info["interpretation"])
            if not fact or info["finding"] not in piece or info["selected"] not in piece or fact in findings:
                raise ValueError("Invalid or repeated evidence "+key)
            if note and note in interpretations:
                raise ValueError("Repeated interpretation "+key)
            findings.add(fact)
            if note:
                interpretations.add(note)
            if info.get("quality")=="source matched" and supported(info["interpretation"],piece):
                finished += 1
            else:
                flagged.append(key)
        cycles += 1
        complete += int(finished==len(pieces))
    return dict(source_cycles=cycles, packets=packets, complete_cycles=complete,
                grounded_findings=len(findings), distinct_interpretations=len(interpretations),needs_review=flagged)


def upgrade(db):
    """Archive old derived records and reset only historical tasks, once."""
    if db.execute("select 1 from settings where name='extraction_v2'").fetchone():
        return
    if db.execute("select 1 from tasks where status='running' or (status='done' and id not like 'H%')").fetchone():
        raise RuntimeError("Expected inactive historical queue")
    with db:
        db.execute("begin immediate")
        for table in ("tasks","reviews","links","signals"):
            db.execute(f"create table v1_{table} as select * from {table}")
        db.execute("delete from reviews")
        db.execute("delete from links where task like 'H%'")
        db.execute("delete from signals where id like 'candidate.%'")
        for cycle,original in db.execute("select cycle,record from history"):
            for index,part in enumerate(chunks(json.loads(original)["findings"])):
                updated = db.execute("update tasks set packet=json_set(packet,'$.excerpt',?) where id=?",
                                     (part,f"H{cycle:04}.{index}"))
                if updated.rowcount != 1:
                    raise ValueError("Missing historical task")
        db.execute("""update tasks set priority=case when id in ('H0601.0','H0602.0','H0603.0') then -2
                      when status='done' then -1 else priority end,
                      status='queued',tries=0,result=null,error=null,finished=null where id like 'H%'""")
        db.execute("insert into settings values('extraction_v2','1')")
