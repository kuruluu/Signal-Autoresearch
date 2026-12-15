"""Bounded advisory-to-diagnostic worker stage. No network requests."""
import json
import hashlib
from statistics import mean
from pathlib import Path
import friday_followup as design

HERE=Path(__file__).resolve().parent
SOURCE="friday_quotes_result.json"
PREFIX="N.friday1."
BLOCKED={"holiday":"No holiday displacement sessions in paired cache",
         "stability":"Only last update retained, no complete sequence"}


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()


def packet(db,name):
    key="D.friday1."+name
    row=db.execute("select packet,result from tasks where id=? and status='done'",(key,)).fetchone()
    if not row:
        return
    p,r=map(json.loads,row)
    if p["role"]!=design.QUESTIONS[name] or p["parent"]!=SOURCE:
        raise ValueError("advisory mismatch")
    if not all(isinstance(r.get(k),str) and r[k].strip() for k in ("hypothesis","control","data","timing")):
        raise ValueError("missing advisory")
    files=["friday_queue.py","friday_quotes.py","quote_source.py","friday_followup.py"]
    return dict(name=name,advisory=digest([p,r]),report=digest(json.loads((HERE/SOURCE).read_bytes())),
                code=digest([(f,(HERE/f).read_text()) for f in files]),promotion=False)


def refill(db,add):
    for name in design.QUESTIONS:
        key=PREFIX+name
        if db.execute("select 1 from tasks where id=?",(key,)).fetchone():
            continue
        p=packet(db,name)
        if p:
            add(db,key,"D.friday1."+name,"friday1",SOURCE,p)


def one(row):
    return row["ap"]-row["bp"],row["ap"]+row["bp"]


def pieces(a,b):
    w,x=one(a)
    v,y=one(b)
    return 10000*w*(1/x-1/y),10000*(w-v)/y


def bounds(a,b):
    def limits(row):
        if row is None:
            return 0.,10.
        w,x=one(row)
        return (10000*w/x,)*2
    l,h=limits(a)
    m,n=limits(b)
    return l-n,h-m


def measure(name):
    if name in BLOCKED:
        return dict(unavailable=BLOCKED[name])
    import friday_quotes as f
    import math
    out={}
    for clock,r in json.loads((HERE/SOURCE).read_bytes()).items():
        pins=[]
        observed=[]
        terms=[]
        sizes=[]
        limits=[]
        quarterly=[]
        for pair,count in zip(f.schedule(),r["coverage"],strict=True):
            both=[]
            for day in pair:
                raw=(f.ROOT/f"{day}_{clock.replace(':','')}.json").read_bytes()
                pins.append(f.q.src.digest(raw))
                items=json.loads(raw)[1]
                both.append([items[s][1][0] if items[s][0]=="ok" else None for s in f.q.SYMBOLS])
            paired=[(a,b) for a,b in zip(*both) if a and b]
            assert len(paired)==count
            limits.extend(bounds(a,b) for a,b in zip(*both))
            if count<6:
                continue
            price,width=map(mean,zip(*(pieces(a,b) for a,b in paired)))
            terms.append((price,width))
            observed.append(price+width)
            quarterly.append(pair[1].month%3==0)
            subset=[math.log(min(b["as"],b["bs"])/min(a["as"],a["bs"]))
                    for a,b in paired if all(abs(one(x)[0]-.01)<1e-8 for x in (a,b))]
            if len(subset)>=6:
                sizes.append(mean(subset))
        if f.q.src.digest("".join(pins).encode())!=r["pin"] or abs(mean(observed)-r["savings"][0])>1e-9:
            raise ValueError("quote drift")
        if name=="depth":
            result=dict(months=len(sizes),change=math.expm1(mean(sizes)) if sizes else None)
        elif name=="missing":
            lo,hi=map(mean,zip(*limits))
            result=dict(lower_bp=lo,upper_bp=hi)
        elif name=="quarter":
            result={label:mean(x for x,q in zip(observed,quarterly) if q==flag)
                    for label,flag in (("quarter_bp",True),("other_bp",False))}
        elif name=="ticks":
            a,b=map(mean,zip(*terms))
            result=dict(price_bp=a,width_bp=b)
        else:
            raise ValueError("unsupported role")
        out[clock]=result
    return out


def execute(db,key,p,ask):
    name=p["name"]
    if key!=PREFIX+name or p!=dict(parent="D.friday1."+name,stage="friday1",source=SOURCE,**packet(db,name)):
        raise ValueError("registration mismatch")
    metrics=measure(name)
    if metrics!=measure(name):
        raise ValueError("replay drift")
    result=dict(metrics=metrics,promotion=False,role=name)
    if name not in BLOCKED:
        result["review"]=ask(key,"Critique this descriptive paired quote check. Savings are prior minus third Friday. "
            "No fill claims. "+design.QUESTIONS[name]+" "+json.dumps(metrics),["limitation","next_test"])
    return result
