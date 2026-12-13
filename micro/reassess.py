"""Read-only archive inventory and deterministic ETF replay."""
import json,re,sqlite3
import discovery as ds
import proposal_audit

def init(db):
    db.execute("create table if not exists screens_v2(trial text primary key, report text not null)")
    db.execute("create table if not exists forward_v2(trial text primary key, registration text not null, decision text)")

def store(db,trial,result):
    db.execute("insert into screens_v2 values(?,?)",(trial,json.dumps(result,allow_nan=False)))

def missing(db):
    return db.execute("""select e.id,e.registration,t.result from tasks t join experiments e
        on json_extract(t.packet,'$.trial')=e.id left join screens_v2 s on s.trial=e.id
        where t.id like '%.D1' and t.status='done' and s.trial is null order by e.id""").fetchall()

def reports(db):
    bad={v["trial"] for v in proposal_audit.report(db).values() if v["issues"]}
    return {k:dict(json.loads(raw),quarantine=k in bad) for k,raw in db.execute(
        "select s.trial,s.report from screens_v2 s join experiments e on s.trial=e.id order by s.trial")}

def summary(db):
    screens=reports(db)
    forward={k:json.loads(raw or "{}") for k,raw in db.execute("select trial,decision from forward_v2")
             if k in screens and not screens[k]["quarantine"] and screens[k]["plan"]==ds.PLAN}
    qualified={k:v for k,v in forward.items() if v.get("confirmed")}
    funded={k:v["funded"] for k,v in qualified.items() if v.get("funded")}
    tiers={str(limit):sorted([k for k,v in funded.items() if v["drawdown"]<=limit/100],
                    key=lambda k:(-funded[k]["net_cagr"],k)) for limit in (50,30,20)}
    return dict(etf_screened=len(screens),etf_watch=[v["kind"] for v in screens.values() if v["leads"] and not v["quarantine"]],
                quarantined=sum(v["quarantine"] for v in screens.values()),forward_registered=len(forward),
                confirmed=len(qualified),contributors=len(tiers["50"]),rankings=tiers)

def archive(db):
    patterns={"inputs":r"missing|inaccessible|unavailable|blocked|vintage|lack of",
              "precision":r"imprecise|inconclusive|uncertain|underpower|low power|cross(?:es|ed)? zero|includes? zero",
              "economics":r"turnover|break.even|gross.positive|transaction cost|slippage",
              "design":r"repair|correct|mismatch|timing|leakage|bias"}
    groups={}
    for n,s,r in db.execute("select cycle,source,record from history order by cycle"):
        tags=[k for k,p in patterns.items() if re.search(p,json.loads(r)["findings"],re.I)]
        groups.setdefault(s,{})[str(n)]=tags
    return groups

if __name__=="__main__":
    db=sqlite3.connect((ds.HERE/"state/lab.db").as_uri()+"?mode=ro",uri=True)
    temp=sqlite3.connect(":memory:")
    db.backup(temp)
    init(temp)
    temp.execute("delete from screens_v2")
    for k,reg,r in missing(temp):
        store(temp,k,ds.etf(json.loads(reg),json.loads(r)))
    data=dict(screens=reports(temp),archive=archive(temp))
    (ds.HERE/"reassessment_v2.json").write_text(json.dumps(data,sort_keys=True,ensure_ascii=True)+"\n")
    for k,v in data["screens"].items():
        print(k,v["kind"],v["screen"]["mean"],v["screen"]["halves"],v["leads"],v["quarantine"])
