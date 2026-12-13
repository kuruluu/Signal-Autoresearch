"""Read-only check of the reviewed trial manifest, no model or data downloads."""
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"micro/transfer_results.json"


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,allow_nan=False).encode()).hexdigest()


def record(db,key):
    def read(suffix):
        row=db.execute("select result,status from tasks where id=?",(key+suffix,)).fetchone()
        if not row or row[1]!="done":
            raise ValueError("Incomplete stage "+suffix)
        return json.loads(row[0])
    proposal=read("")
    audit=read(".A")
    score=read(".A.T")
    verify=read(".A.T.V")
    attrib=read(".A.T.V.D1")
    trial=verify["trial"]
    raw,status,result=db.execute("select registration,status,result from experiments where id=?",(trial,)).fetchone()
    if (proposal!=json.loads(raw) or score!=json.loads(result) or score["status"]!=status
            or status!=verify["status"] or audit["status"]!="registered" or audit["audit"]["exclusions"]
            or digest(proposal["formula"])!=proposal["formula_hash"]):
        raise ValueError("lineage mismatch")
    original={str(i):json.loads(r)["findings"] for i,r in db.execute("select cycle,record from history")
              if str(i) in proposal["parents"]}
    if digest(original)!=proposal["evidence"]:
        raise ValueError("source digest")
    primary=score["horizons"]["5"]
    if abs(verify["replay"]["primary_ic"]-primary["ic"])>1e-10 or abs(
            verify["replay"]["paired_gain"]-primary["gain"])>1e-10:
        raise ValueError("replay mismatch")
    return dict(id=key,trial=trial,protocol=proposal["protocol"]["version"],
        source=proposal["parents"],source_digest=proposal["evidence"],formula=proposal["formula"],
        sign=proposal["sign"],modifier=proposal["interpretation"]["modifier"],
        registration_hash=digest(proposal),score_hash=digest(score),verification=verify,
        interval=primary["ci"],cagr={n:{k:b["cagr"] for k,b in a.items()} for n,a in score["books"].items()},
        stress_drawdown=score["books"]["candidate"]["15"]["drawdown"],
        attribution={n:[a["ic"],a["stress_cagr"]] for n,a in attrib["metrics"].items()})


def database():
    return sqlite3.connect((ROOT/"micro/state/lab.db").as_uri()+"?mode=ro",uri=True)


if __name__=="__main__":
    db=database()
    for r in json.loads(MANIFEST.read_text()):
        if record(db,r["id"])!=r:
            raise ValueError("aggregate disagreement")
        print(r["trial"],"verified")
