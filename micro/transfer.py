"""Mechanism-specific design grammar. Source quotations are immutable."""
import json
import formula
import panel

# Each group has a separate, identified historical contrast. Only the proposed
# transfer can be tested here. Original blocked replications stay blocked.
STUDIES={
    "selloff":(325,327,328,329),
    "intermediate":(200,),
}
ANCHORS={"selloff":"previous-session SPY open-to-close decline reversal",
         "intermediate":"intermediate12-to7months priorformation"}
MODIFIERS={"selloff":{"none":("reversal",1),"volatility":("liquidity",-1),
                      "relative dollar volume":("pressure",-1)},
           "intermediate":{"none":("skip",1),"volatility":("strength",1)}}


def prepare(db,name):
    facts={}
    for cycle in STUDIES[name]:
        row=db.execute("select record from history where cycle=?",(cycle,)).fetchone()
        if not row:
            return
        facts[str(cycle)]=json.loads(row[0])["findings"]
    if ANCHORS[name] not in next(iter(facts.values())):
        return
    return dict(facts=facts,evidence=formula.digest(facts),design=name)


def propose(packet,key,ask):
    name=packet["design"]
    facts=packet["facts"]
    if formula.digest(facts)!=packet["evidence"] or list(map(int,facts))!=list(STUDIES[name]):
        raise ValueError("changed evidence")
    if name=="selloff":
        excerpt="325 "+facts["325"].split(". ")[0]+". 327 "+facts["327"]+" 329 "+facts["329"]
        hypothesis="Recent peer losers rebound over the next five sessions"
        predictor="negative peer-relative five-session close price change"
    else:
        excerpt="200 "+facts["200"][:275]+" ... "+facts["200"][-286:]
        hypothesis="Intermediate winners continue to outperform over the next five sessions"
        predictor="21-session skipped 126-session price strength"
    choices=dict(modifier=[*MODIFIERS[name],"abstain"],
        alternative=["sector beta","bid-ask bounce","common trend","liquidity premium"],
        falsifier=["no incremental IC","fails after costs","unstable sign","no gain over components"])
    prompt=("Design a NEW ETF ranking hypothesis, not a replication. Given "+predictor+
        ", choose ONE modifier. none tests the predictor alone. Other choices multiply centered ranks "
        "to test stronger predictability at high modifier levels. Abstain if unsupported. "
        "Give short economic reasoning in mechanism. Cite no invented evidence. Original facts:\n"+excerpt)
    reply=ask(key,prompt,["modifier","alternative","falsifier","mechanism"],choices)
    if reply["modifier"]=="abstain":
        return dict(status="retired",interpretation=reply)
    if reply["mechanism"].strip().casefold() in prompt.casefold():
        return dict(status="inconclusive",interpretation=reply,needs_review="copied rationale")
    modifier=reply["modifier"]
    kind,sign=MODIFIERS[name][modifier]
    tree=formula.canonical(formula.expression(kind))
    condition="all observations" if modifier=="none" else "centered rank interaction with "+modifier
    inputs=["close"]+(["volume"] if kind=="pressure" else [])
    return dict(status="data audit",kind=kind,family=kind,sign=sign,formula=tree,
        formula_hash=formula.digest(tree),parents=list(facts),evidence=packet["evidence"],
        protocol=panel.PROTOCOL,extension="model-designed ETF transfer on reused data, no original replication",
        interpretation=dict(**reply,hypothesis=hypothesis,condition=condition,required=inputs,
            falsification=reply["falsifier"],design="transfer-1"))
