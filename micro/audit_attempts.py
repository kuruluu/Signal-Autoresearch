"""Screen the frozen proposal backlog. Never assign a new source to an old trial."""
import json,sqlite3,re
from collections import Counter
from discovery import HERE
from proposal_audit import compatible

def run(db):
    records={}
    for key,p,r in db.execute("""select id,packet,result from tasks where status='done'
        and json_extract(packet,'$.stage')='synthesis' and finished<=1797188552.419617 order by id"""):
        p,r=json.loads(p),json.loads(r)
        source=p["source"]
        facts={str(n):json.loads(row)["findings"] for n,row in db.execute(
            "select cycle,record from history where source=?",(source,))}
        # Exclude trailing references to the next paper and unrelated group excerpts.
        paper=re.match(r"p(\d+)_",source)
        if paper:
            facts={k:re.split(r"P(?!0*"+str(int(paper[1]))+r"(?!\d))\d+",v)[0] for k,v in facts.items()}
        options=compatible(facts)
        route={"data audit":"quarantine","blocked":"keep blocked","retired":"preserve abstention"}.get(r["status"])
        if not route:
            route="manual source review" if options else "no direct menu match"
        records[key]=dict(source=source,old=r["status"],route=route,lexical_matches=options)
    return records

if __name__=="__main__":
    db=sqlite3.connect((HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    rows=run(db)
    (HERE/"attempts_v2.json").write_text(json.dumps(rows,indent=2)+"\n")
    print(Counter(v["route"] for v in rows.values()))
    print([v["source"] for v in rows.values() if v["route"]=="manual source review"])
