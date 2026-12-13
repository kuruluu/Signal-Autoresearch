"""Stable identities, separate evidence and proposed interpretations."""
import json
import re

SEEDS = [
    ("dividend_month",667,"Dividend seasonality","Historically reproduced","Expected dividend month minus off-cycle portfolio","Stock ranking","Incomplete later coverage"),
    ("btc_hourly",695,"Hour-specific BTC momentum","Historically reproduced","UTC r8 predicts r22","Execution timing","2023 persistence uncertain and friction budget 0.96 bp per side"),
    ("baltic_dry",702,"Baltic Dry Index","Inconclusive","Delayed shipping index change predicts SPY","Monthly exposure","47 forecasts and comparator turnover distortion"),
    ("p172",242,"Industry-neutral low beta","Historically reproduced","Beta ranking within industries","Risk allocation","Borrow, financing and dated weights missing"),
    ("friday_earnings",603,"Friday earnings drift","Data blocked","Friday announcement surprise interaction","Attention","Point-in-time analyst history required"),
]

def initialize(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS signals(
        id TEXT PRIMARY KEY, family TEXT, feature TEXT, classification TEXT,
        definition TEXT, role TEXT, limitation TEXT, source TEXT, details TEXT);
    CREATE TABLE IF NOT EXISTS links(signal TEXT,task TEXT,PRIMARY KEY(signal,task));
    CREATE TABLE IF NOT EXISTS discoveries(id TEXT PRIMARY KEY, parent TEXT, proposal TEXT);
    """)
    with db:
        for family,cycle,feature,status,definition,role,limit in SEEDS:
            db.execute("insert or ignore into signals values(?,?,?,?,?,?,?,?,?)",
                ("seed."+family,family,feature,status,definition,role,limit,"cycle "+str(cycle),"{}"))

def record(db,key,packet,result):
    if key.startswith("H"):
        feature = result["feature"].strip()
        if feature.lower().strip(".") in ("none","n/a","unknown","no signal"):
            return
        family = packet["source"]
        identifier = "candidate."+family+"."+re.sub("[^a-z0-9]","",feature.lower())[:90]
        db.execute("insert or ignore into signals values(?,?,?,?,?,?,?,?,?)",
            (identifier,family,feature,"Proposed",result["finding"],"unverified historical extraction",
             result["interpretation"],str(packet["cycle"]),json.dumps(packet["evidence"])))
    elif key.startswith("D"):
        db.execute("insert or ignore into discoveries values(?,?,?)",(key,packet["parent"],json.dumps(result)))
        return
    else:
        m = result["metrics"]
        positive = min(m["halves"])>0 and min(m.get("gain_over_each",{"single":1}).values())>0
        status = "Exploratory predictive value" if positive else "Inconclusive"
        identifier = key
        db.execute("insert or ignore into signals values(?,?,?,?,?,?,?,?,?)",
            (key,"SPY"," + ".join(packet["names"]),status,json.dumps(packet["definitions"]),
             "one-session return forecast",result["limitation"],packet["digest"],json.dumps(packet["protocol"])))
    db.execute("insert or ignore into links values(?,?)",(identifier,key))

def propose(db,enqueue):
    for row in db.execute("select * from signals where id like 'seed.%' or id like 'S1.%'"):
        enqueue("D."+row["id"],20,dict(parent=row["id"],definition=row["definition"],
            limitation=row["limitation"],role=row["role"]))

def render(db):
    lines = []
    for row in db.execute("select * from signals order by id"):
        lines.append(" | ".join(str(row[k]) for k in ("id","classification","feature","definition","limitation","source")))
    return lines
