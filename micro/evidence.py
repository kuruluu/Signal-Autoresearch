"""Source-only indexing. Never infer timing from a generated headline."""
import json
import re
import formula

# The pattern identifies the study to retrieve. It is not a predictor.
TOPICS={
    "dividend":r"divseason|dividend[ -]month",
    "earnings":r"friday.+earnings|earnings.+friday",
    "beta":r"industry.neutral.{0,25}BAB|industry.neutral.+beta",
    "hour":r"BTC.{0,50}(r8|hour)|hourly BTC",
    "freight":r"Baltic Dry|\bBDI\b",
    "momentum":r"momentum|relative strength|price proximity",
    "reversal":r"reversal|liquidity provision",
}


def topics(text):
    return {tag for tag,pattern in TOPICS.items() if re.search(pattern,text,re.I)}


def group(db,source):
    match=re.match(r"^(p[0-9]+)_",source)
    paper=match[1] if match else source
    rows=db.execute("select cycle,source,record from history where source=? or substr(source,1,?)=? order by cycle",
                    (source,len(paper)+1,paper+"_"))
    facts=[]
    for cycle,experiment,raw in rows:
        record=json.loads(raw)
        facts.append(dict(cycle=cycle,experiment=experiment,excerpt=record["findings"],
                          files=record["evidence"],reopen=record.get("next_step","")))
    return dict(paper=paper,experiment=source,evidence=facts,digest=formula.digest(facts),
                mechanisms=sorted(topics(" ".join(r["excerpt"] for r in facts))))


def packet(facts):
    # Include first mechanism, failures, data corrections and the last decision.
    items=list(facts.items())
    chosen=[]
    for pattern in (r"momentum|dividend|reversal|volatility|neutral|rank",r"fail|negative|blocked|insufficient",
                    r"correct|errat|revis|overlap",r"positive|reproduced"):
        for k,v in reversed(items):
            if re.search(pattern,v,re.I) and k not in chosen:
                chosen.append(k)
                break
    for k in [items[-1][0],items[0][0]]:
        if k not in chosen:
            chosen.append(k)
    return "\n".join(k+" "+facts[k][:190] for k in chosen[:5])


def compare(db,cases):
    report={}
    for mode in ("v1_tasks","tasks","group"):
        misses=[]
        unsupported=[]
        matched=[]
        names=[]
        skipped=[]
        for task,gold in cases.items():
            row=db.execute("select packet,result from tasks where id=? and status='done'",(task,)).fetchone()
            old=db.execute("select packet,result from v1_tasks where id=? and status='done'",(task,)).fetchone()
            if not row or not old or json.loads(old[0])["excerpt"]!=json.loads(row[0])["excerpt"]:
                skipped.append(task)
                continue
            matched.append(task)
            source=json.loads(row[0])["source"]
            if mode=="group":
                labels=set(group(db,source)["mechanisms"])
            else:
                label=json.loads((old if mode=="v1_tasks" else row)[1])["feature"]
                labels=topics(label)
                if label.lower()!="none":
                    names.append(label)
            if gold not in labels:
                misses.append(task)
            if labels-{gold}:
                unsupported.append(task)
        report[mode]=dict(matched=len(matched),unmatched=skipped,missed=misses,other_topics=unsupported,
                          repeated_feature_strings=len(names)-len(set(names)))
    return report


if __name__=="__main__":
    import sqlite3
    db=sqlite3.connect("file:micro/state/lab.db?mode=ro",uri=True)
    cases=json.load(open("micro/reference_set.json"))
    for split,items in cases.items():
        print(split,json.dumps(compare(db,{k:v[0] for k,v in items.items()})))
