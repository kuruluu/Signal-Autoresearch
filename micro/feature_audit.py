"""Post-hoc source-span audit for the first 241 completed v3 packets. Never change model records."""
import collections
import hashlib
import json
from pathlib import Path
import sqlite3

HERE=Path(__file__).resolve().parent
CUTOFF=1797227279.5899436
# Manual evidence annotations, not a fitted vocabulary or a general recall benchmark.
# Later outcomes are explicitly linked, never included in a formation-time predictor.
ANNOTATIONS={
    "H0097.0":("historical-beta","imprecise",[97]),
    "H0131.0":("Mom6m","stock pair registered",[130,131,132]),
    "H0134.0":("asset-growth","need point-in-time fundamentals and investable returns",[134,135]),
    "H0137.0":("accruals","failed persistence",[137]),
    "H0138.0":("gross profitability","need point-in-time fundamentals and investable returns",[138,139,140]),
    "H0156.0":("SPYROD","paired forecast losses uncertain",[156]),
    "H0188.0":("TECHPCR","historical reconstruction only",[187,188]),
    "H0203.0":("EarningsSurprise","liquid subset failed precision gate",[203,204]),
    "H0207.0":("operating profitability","input mismatch, no native test",[207]),
    "H0212.0":("FailureProbability","metadata only, review construction",[212]),
    "H0270.0":("Skvw","later forecast failed despite native effect",[269,270,271]),
    "H0701.0":("BDI","unstable split, comparator cost sensitivity",[701,702]),
}
NONPREDICTORS={
    "H0034.0":"paper identifier","H0039.0":"archive identifier","H0045.0":"paper identifier",
    "H0103.0":"return convention diagnostic","H0135.0":"paper identifier",
    "H0149.0":"calendar alignment procedure","H0191.0":"model name",
    "H0206.0":"smoothing parameter","H0702.0":"comparator cost assumption",
}

def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()

def audit(db):
    records={}
    counts=collections.Counter()
    for key,packet,raw in db.execute("""select id,packet,result from tasks where id like 'H%'
            and status='done' and finished<=? order by id""",(CUTOFF,)):
        p=json.loads(packet)
        text=p["excerpt"]
        r=json.loads(raw)
        feature=r["feature"]
        if r["finding"] not in text:
            raise ValueError("finding source mismatch "+key)
        if key in ANNOTATIONS:
            phrase,route,cycles=ANNOTATIONS[key]
            if p["cycle"] not in cycles or text.count(phrase)!=(4 if key=="H0212.0" else 1):
                raise ValueError("annotation drift "+key)
            start=text.index(phrase)
            if key=="H0212.0" and not text[:start].endswith("Selectedmetadata"):
                raise ValueError("ambiguous metadata")
            disposition="recovered" if feature=="none" else "retained"
            if disposition=="retained" and phrase.casefold()!=feature.casefold():
                raise ValueError("changed feature "+key)
            records[key]=dict(phrase=phrase,offset=[start,start+len(phrase)],route=route,cycles=cycles,
                 related_digests=[sha(db.execute("select record from history where cycle=?",(n,)).fetchone()[0]) for n in cycles])
        elif key in NONPREDICTORS:
            if feature=="none" or feature.casefold() not in text.casefold():
                raise ValueError("changed candidate "+key)
            disposition="exclude from predictor count"
            records[key]=dict(route=NONPREDICTORS[key])
        elif feature!="none":
            raise ValueError("unreviewed candidate "+key)
        else:
            counts["unadjudicated abstention"]+=1
            continue
        counts[disposition]+=1
        records[key].update(disposition=disposition,excerpt_sha256=sha(text),result_sha256=sha(raw))
    if sum(counts.values())!=241 or set(records)!=set(ANNOTATIONS)|set(NONPREDICTORS):
        raise ValueError("snapshot mismatch")
    return dict(cutoff=CUTOFF,counts=dict(counts),reviews=records)

if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    result=audit(db)
    print(result["counts"])
    path=HERE/"feature_audit.json"
    if path.exists():
        if result!=json.loads(path.read_bytes()):
            raise ValueError("historical audit changed")
    else:
        path.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf8")
    import extraction
    for key,item in result["reviews"].items():
        packet,raw=db.execute("select packet,result from tasks where id=?",(key,)).fetchone()
        text=json.loads(packet)["excerpt"]
        original=json.loads(raw)["feature"]
        if key in NONPREDICTORS:
            assert extraction.predictor_span(original,text)=="none"
        elif item["disposition"]=="recovered":
            assert item["phrase"] in extraction.hints(text)
        else:
            assert extraction.predictor_span(original,text)==original
    print("Reviewed span routing passed. No model inference or historical changes.")
