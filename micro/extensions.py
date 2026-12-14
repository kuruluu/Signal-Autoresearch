"""Reviewed proxy definitions for the remaining three sector family slots."""
import json
import formula
import panel

RULES={
    "intermediate12":((200,),1,"94c59d590c0f43d812ebf7ea381bb783d5381da307c2f815497e38b43520c97e",
        "P147 intermediate continuation. Months 12 to 7 via raw 252 to 126 session close ratio. Confound: sector trends."),
    "day_reversal":((325,327,329),-1,"7084a4a54fffeb29d458fe3762f1bbd957f44a2dd4b1e7c91ca73c5eab55df7b",
        "Temporary selling pressure. Replace SPY intraday decline with peer close-to-close underperformance. Overnight gaps and costs may dominate."),
    "defensive60":((240,241,242),-1,"8735ff26ade0f7c4af1e89d52b14ee68b6733838e64d9e38c4fa8dbee877e225",
        "P172 inspired defensive exposure. Replace within-industry beta with 60-session sector close-return dispersion over time. Sector bets are a confound.")
}

def packet(db,kind):
    cycles,sign,expected,reason=RULES[kind]
    facts={}
    for cycle in cycles:
        row=db.execute("select record from history where cycle=?",(cycle,)).fetchone()
        if row:
            facts[str(cycle)]=json.loads(row[0])["findings"]
    return dict(extension_kind=kind,evidence=formula.digest(facts),parents=list(facts),
                formula=formula.canonical(formula.expression(kind)),sign=sign,reason=reason)

def enqueue(db,add):
    for kind in RULES:
        add(db,"N.proxy2."+kind,None,"source_rule","proxy2."+kind,packet(db,kind))

def compile_rule(db,p):
    kind=p["extension_kind"]
    fresh=packet(db,kind)
    if fresh["evidence"]!=RULES[kind][2] or any(p.get(k)!=v for k,v in fresh.items()):
        return dict(status="blocked",reopen="Check source and formula drift against frozen proxy.")
    return dict(**fresh,status="data audit",kind=kind,family=kind,protocol=panel.PROTOCOL,
                formula_hash=formula.digest(fresh["formula"]),
                extension="Exploratory transfer on viewed sector dates. Native results unchanged.",
                interpretation=dict(mechanism=fresh["reason"],required="regular closes",condition="all dates",
                    falsification="no incremental rank gain or no stressed advantage against both controls"))
