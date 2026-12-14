"""One bounded local-model proposal per reviewed evidence bundle, with no outcome feedback."""
import json
import statistics
import formula
import panel

# cycles, source digest, sign, near endpoint, far endpoint, endpoint averaging widths
SOURCES={
    "medium":((130,131,132),"ffd6e03dbf06cfe6e4120341824a9df0941668f68ea6da66d0d8c8d08822607d",
              1,(0,21),(105,126),(3,5)),
    "distant":((118,119),"d9327c871d58405b2686ba62f4b917fd6178fb8135fd424f9dc3d2abb0633a55",
               -1,(63,126),(210,240),(5,10)),
    "intermediate":((200,),"94c59d590c0f43d812ebf7ea381bb783d5381da307c2f815497e38b43520c97e",
                    1,(105,126),(231,242),(5,10)),
    "pressure_decay":((325,327,329),"7084a4a54fffeb29d458fe3762f1bbd957f44a2dd4b1e7c91ca73c5eab55df7b",
                      -1,(0,1),(3,5),(2,3)),
}
FAMILY=150

def packet(db,name):
    cycles,expected,*_=SOURCES[name]
    facts={}
    for n in cycles:
        row=db.execute("select record from history where cycle=?",(n,)).fetchone()
        if row:
            facts[str(n)]=json.loads(row[0])["findings"]
    return dict(bundle=name,evidence=formula.digest(facts),facts=facts)

def enqueue(db,add):
    for name in SOURCES:
        add(db,"N.compose1."+name,None,"design","compose1."+name,packet(db,name))

def tree(near,far,width):
    def point(offset):
        mean=["mean","close",width]
        return ["lag",mean,offset] if offset else mean
    return formula.canonical(["ratio",point(near),point(far)])

def build(p,answer):
    name=p["bundle"]
    cycles,expected,sign,*options=SOURCES[name]
    if p["evidence"]!=expected or formula.digest(p["facts"])!=expected:
        raise ValueError("source drift")
    values=[int(answer[key]) for key in ("near","far","width")]
    if any(v not in choices for v,choices in zip(values,options)):
        raise ValueError("unregistered parameter")
    expr=tree(*values)
    return dict(status="data audit",kind="smooth_"+name,family="compose1",bundle=name,
                sign=sign,formula=expr,formula_hash=formula.digest(expr),protocol=panel.PROTOCOL,
                parents=list(map(str,cycles)),evidence=expected,contrasts=FAMILY,
                extension="Exploratory sector proxy only. No historical promotion or forward approval.",
                interpretation=dict(**answer,condition="all dates",required="raw regular closes",
                    falsification="no residual IC or stressed growth advantage over both controls"))

def propose(db,p,key,ask):
    name=p["bundle"]
    cycles,expected,sign,*options=SOURCES[name]
    if packet(db,name)["evidence"]!=expected or p["evidence"]!=expected or formula.digest(p["facts"])!=expected:
        return dict(status="blocked",reopen="review source changes")
    choices={k:list(map(str,v)) for k,v in zip(("near","far","width"),options)}
    choices.update(decision=["propose","abstain"],alternative=["market exposure","stale prices","trading costs"])
    effect="continuation" if sign==1 else "reversal"
    prompt=("Design ONE new five-session relative sector ETF "+effect+" proxy, not a replication. "
            "Choose near and far session lags and common averaging width. Ratio of mean raw closes "
            "ending at near versus far lag. Explain in mechanism why this timing and smoothing "
            "could capture "+effect+". Abstain if unsupported. Never claim success. Choices "
            +str(choices)+" Historical evidence:\n"+"\n".join(k+" "+v[:320] for k,v in p["facts"].items()))
    answer=ask(key,prompt,[*choices,"mechanism"],choices)
    if answer["decision"]=="abstain":
        return dict(status="retired",interpretation=answer)
    reason=answer["mechanism"].strip().casefold()
    if len(reason.split())<4 or reason in prompt.casefold():
        return dict(status="inconclusive",interpretation=answer,needs_review="unexplained design")
    return build(p,answer)

def validate(db,reg):
    answer=dict(reg["interpretation"])
    for k in ("condition","required","falsification"):
        del answer[k]
    if answer["decision"]!="propose" or build(packet(db,reg["bundle"]),answer)!=reg:
        raise ValueError("composition registration drift")

def scalar(reg,closes,i):
    a=reg["interpretation"]
    width=int(a["width"])
    def average(key):
        end=i-int(a[key])+1
        if end<width:
            raise ValueError("insufficient history")
        return statistics.mean(closes[end-width:end])
    return average("near")/average("far")

def score(reg):
    result=panel.score(reg)
    for h in result["horizons"].values():
        h["adjusted_p"]=min(1.,h["adjusted_p"]*FAMILY/54)
    result.update(status="exploratory",contrasts=FAMILY)
    return result
