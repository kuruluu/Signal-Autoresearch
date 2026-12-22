"""Persistent evidence -> constrained proposal -> trial -> independent verification."""
import hashlib
import json
from pathlib import Path
import re
import time
import formula
import panel
import reference
import evidence
import dispatch
import transfer
import proposal_audit
import reviewed
import discovery
import reassess
import composition
import preopen

PROMPT="MICRO_SIGNAL_IMPLEMENTATION_PROMPT.txt"
VERSION="sector-1"
BLOCK={
    "dividend_month_audit":"Require formation-time dividend history, expected month from prior payments only, dated peers, delistings and fills. For archive repair require identical overlap within 1e-8 percentage points. No splicing or realized dates.",
    "friday_earnings_audit":"Require first public release timestamp, pre-release consensus vintage, congestion and point-in-time sector membership. Filing alone fails.",
    "stocks":"Require historical US common-stock identifiers, mapping, listing and exit dates, delisting proceeds, dated sectors, splits, cash distributions, halts, raw prices and volume.",
    "preclosure":"Require known closure calendar, expiry and index rebalance flags. Separate reopening gap. Require earlier quotes and cutoffs for pre-close orders.",
    "fund_events":"Require dated index notices, point-in-time holdings, NAV publication timestamps and subsequent quotes.",
}
MENU={"high":"close / trailing 252 close high","skip":"close[-21] / close[-126]",
      "reversal":"negative peer-relative five-session price ratio",
      "strength":"centered ranks of skip times volatility",
      "pressure":"centered ranks of five-session price ratio times relative dollar volume",
      "liquidity":"centered ranks of five-session price ratio times volatility"}


def initialize(db,include_designs=True):
    if hashlib.sha256(Path(PROMPT).read_bytes().replace(b"\r\n",b"\n")).hexdigest()!="e99b20be37e8f261ef464780e3415bf27140dd563e73241eb7d7d7a270bf9f06":
        raise ValueError("implementation mandate changed")
    db.executescript("""
    create table if not exists stages(id text primary key, parent text, stage text, added real, source text);
    create table if not exists experiments(id text primary key, fingerprint text unique, registration text, status text, result text);
    create table if not exists attempts(id text primary key, evidence text, proposal text, trial text);
    create table if not exists checks(n integer primary key, evidence text, acceptance text, outcome text);
    create table if not exists usage_log(at real, task text, elapsed real, cpu real, temp real, succeeded integer);
    """)
    dispatch.install(db)
    with db:
        reassess.init(db)
        for trial,raw,diag in reassess.missing(db):
            reassess.store(db,trial,discovery.etf(json.loads(raw),json.loads(diag)))
        reviewed.init(db)
        if include_designs:
            import common_spreads
            if common_spreads.ARCHIVE.is_file() and all((common_spreads.folder(k)/f).is_file()
                    for k in common_spreads.ALL for f in ("registration.json","results.json")):
                common_spreads.enqueue(db,add)
            import stock_pair
            stock_pair.enqueue(db,add)
            import extensions
            extensions.enqueue(db,add)
            composition.enqueue(db,add)
            reviewed.plan(db,add)
            for key,trial,raw in db.execute("""select id,json_extract(packet,'$.trial'),result from tasks
                    where status='done' and id like 'N.%.D1' and json_extract(packet,'$.stage')='diagnostics'""").fetchall():
                preopen.enqueue(db,add,key,trial,json.loads(raw))
        for source in ["p06_sector_feasibility",*BLOCK]:
            seed(db,source)
        for key,raw in db.execute("select id,packet from tasks where status='done' and id like 'N.%' and json_extract(packet,'$.stage')='synthesis'"):
            explicit(db,key,json.loads(raw))
        seed(db,"p147_audit")
        if include_designs:
            import risk
            registration=risk.register()
            trial=registration["id"]
            task="N."+trial
            if not db.execute("select 1 from experiments where id=?",(trial,)).fetchone():
                db.execute("insert into experiments values(?,?,?,?,null)",
                    (trial,registration["formula_hash"],json.dumps(registration),"data audit"))
                db.execute("insert into attempts values(?,?,?,?)",
                    (task,registration["evidence"],json.dumps(registration),trial))
                add(db,task,None,"audit","crypto_asymmetry_audit",dict(trial=trial))
            for name in transfer.STUDIES:
                packet=transfer.prepare(db,name)
                if packet:
                    add(db,"N.transfer1."+name,None,"design",name,packet)
        for row in db.execute("select distinct json_extract(packet,'$.source') from tasks where id like 'H%' and status='done'"):
            seed(db,row[0])
        for row in db.execute("select id,source,packet from (select stages.id,stages.source,tasks.packet from stages join tasks using(id) where stages.stage='verify' and tasks.status='done')"):
            auxiliary(db,row[0],row[1],json.loads(row[2])["trial"])


def auxiliary(db,parent,source,trial):
    if trial.startswith("risk."):
        return
    add(db,parent+".D1",parent,"diagnostics",source,dict(trial=trial,
        protocol="exploratory attribution 1, fixed ridge 25 and standardized ranks, 78 burn-in, 26 forward, purge one decision. No promotions"))


def explicit(db,parent,p):
    # Independently extract only a fully specified rule from the original document.
    if p["source"]!="p06_sector_feasibility":
        return
    path=Path("research/replication_first/p06_sector_feasibility/REGISTRATION.txt")
    raw=" ".join(path.read_text(encoding="utf8").split())
    match=re.search(r"rank by raw close divided by the maximum of the last (\d+) regular-session closes including formation day\.",raw)
    if not match or int(match[1])!=252 or "three highest" not in raw:
        return
    add(db,parent+".R1",parent,"source_rule",p["source"],dict(facts=p["facts"],evidence=formula.digest(raw),
        excerpt=match[0],window=int(match[1]),path=path.as_posix()))


def add(db,key,parent,stage,source,packet):
    db.execute("insert or ignore into stages values(?,?,?,?,?)",(key,parent,stage,time.time(),source))
    db.execute("insert or ignore into tasks(id,priority,packet) values(?,2,?)",
               (key,json.dumps(dict(parent=parent,source=source,stage=stage,**packet))))


def seed(db,source):
    key="N."+VERSION+"."+formula.digest(source)[:14]
    if db.execute("select 1 from stages where id=?",(key,)).fetchone():
        return
    rows=[json.loads(r[0]) for r in db.execute("select record from history where source=? order by cycle",(source,))]
    if source=="dividend_month_audit":
        rows=[json.loads(r[0]) for r in db.execute("select record from history where cycle between 664 and 669 order by cycle")]
    if not rows and source not in BLOCK and source!="SPY":
        return
    facts={str(r["cycle"]):r["findings"] for r in rows}
    if source=="SPY":
        facts["reference"]="SPY open-to-open reference only. Can a market mechanism transfer to relative ETF ranks?"
    if source=="p06_sector_feasibility":
        facts["registration"]=Path("research/replication_first/p06_sector_feasibility/REGISTRATION.txt").read_text(encoding="utf8")[:425]
    group=evidence.group(db,source)
    for r in group["evidence"]:
        facts.setdefault(str(r["cycle"]),r["excerpt"])
    add(db,key,None,"synthesis",source,dict(facts=facts,evidence=formula.digest(facts),group=group))


def compact(facts):
    if "registration" not in facts:
        return evidence.packet(facts)
    pairs=sorted(facts.items(),key=lambda r:(
        0 if r[0]=="registration" else 1 if re.search("fail|correct|blocked|gate|revis",r[1],re.I) else 2))
    return "\n".join(k+" "+v[:230] for k,v in pairs[:4])


def run(db,key,p,ask):
    stage,source=p["stage"],p["source"]
    if stage=="pair1":
        import pair_translation
        return pair_translation.execute(db,key,p,ask)
    if stage=="sources1":
        if source=="w05b":
            import source_five_b
            return source_five_b.execute(db,key,p,ask)
        if source=="w05":
            import source_five
            return source_five.execute(db,key,p,ask)
        if source=="w04":
            import source_four
            return source_four.execute(db,key,p,ask)
        if source=="w03":
            import source_papers
            return source_papers.execute(db,key,p,ask)
        if source=="w02":
            import source_next
            return source_next.execute(db,key,p,ask)
        import source_wave
        return source_wave.execute(db,key,p,ask)
    if stage=="discovery2":
        import discovery_v2
        return discovery_v2.execute(db,key,p,ask)
    if stage=="discovery1":
        import auto_discovery
        return auto_discovery.execute(db,key,p,ask)
    if stage=="direction1":
        import direction_pipeline
        return direction_pipeline.execute(db,key,p,ask)
    if stage=="spytail1":
        import spy_tail
        return spy_tail.execute(key,p,ask)
    if stage=="active1":
        import active_risk
        return active_risk.execute(key,p,ask)
    if stage=="downbeta1":
        import down_beta
        return down_beta.execute(key,p,ask)
    if stage=="quotechoice1":
        import quote_choice
        return quote_choice.execute(key,p,ask)
    if stage=="stockquote2":
        import stock_quote_transfer
        return stock_quote_transfer.execute(db,key,p,ask)
    if stage=="stockquote1":
        import stock_quote_forecast
        return stock_quote_forecast.execute(key,p,ask)
    if stage=="calvol1":
        import calendar_volume
        return calendar_volume.execute(key,p,ask)
    if stage=="interpret1":
        import interpretation_probe
        return interpretation_probe.execute(key,p,ask)
    if stage=="friday1":
        import friday_queue
        return friday_queue.execute(db,key,p,ask)
    if stage=="activity2":
        import activity_queue
        return activity_queue.execute(db,key,p,ask)
    if stage=="common_spreads":
        import common_spreads
        return common_spreads.run(p)
    if stage=="preopen":
        return preopen.run(db,p)
    if stage=="stock_pair":
        import stock_pair
        return stock_pair.run(p)
    if stage=="reviewed":
        return reviewed.run(p)
    if stage=="design":
        if "bundle" in p:
            return composition.propose(db,p,key,ask)
        return transfer.propose(p,key,ask)
    if stage=="source_rule":
        if "extension_kind" in p:
            import extensions
            return extensions.compile_rule(db,p)
        tree=formula.canonical(["ratio","close",["max","close",p["window"]]])
        return dict(status="data audit",kind="high",sign=1,formula=tree,formula_hash=formula.digest(tree),
            family="high",parents=list(p["facts"]),evidence=p["evidence"],protocol=panel.PROTOCOL,
            extension="Python source compiler. Five-session transfer, previously viewed and fixture-tested. Original monthly failure retained.",
            interpretation=dict(mechanism="Price proximity may proxy persistent relative strength",
                alternative="Momentum or sector beta",condition="All eligible sessions",
                required="Trailing regular closes",falsification="No incremental paired rank gain over momentum"))
    if stage=="synthesis":
        if source in BLOCK:
            return dict(status="blocked",reopen=BLOCK[source])
        allowed=proposal_audit.compatible(p["facts"])
        menu=list(allowed)
        if not menu:
            return dict(status="blocked",reopen="No matching operator in sector menu. Review source-specific design.")
        prompt=("Propose ONE new exploratory five-session US sector ETF ranking transfer from these historical facts. "
            "Choose kind and direction (+ means buy highest raw score). Use abstain if unrelated, blocked for missing inputs. "
            "Identify a plausible confound, condition (all dates allowed), measurable falsifier and daily price inputs. "
            "Do not claim original study tested this transfer. Cite a supplied cycle in mechanism. "
            +str({k:(MENU[k],allowed[k][:3]) for k in menu})+"\n"+compact(p["facts"]))
        choices=dict(kind=menu+["abstain","blocked"],direction=["+","-"])
        reply=ask(key,prompt,["kind","direction","mechanism","alternative","condition","falsification","required"],choices)
        kind=reply["kind"]
        if kind=="blocked":
            return dict(status="blocked",reopen=reply["required"],interpretation=reply)
        if kind=="abstain":
            return dict(status="retired",interpretation=reply)
        reasons=proposal_audit.issues(reply,p["facts"])
        if not set(allowed.get(kind,[])).intersection(re.findall(r"\b\d+\b",reply["mechanism"])):
            reasons.append("cycle does not support operator")
        if reasons:
            return dict(status="inconclusive",interpretation=reply,needs_review=reasons)
        tree=formula.canonical(formula.expression(kind))
        return dict(status="data audit",interpretation=reply,kind=kind,sign=1 if reply["direction"]=="+" else -1,
                    formula=tree,formula_hash=formula.digest(tree),family=kind,
                    protocol=panel.PROTOCOL,parents=list(p["facts"]),evidence=p["evidence"],
                    extension="exploratory sector transfer, previously viewed dates")
    if stage=="audit":
        try:
            report=panel.audit(panel.panel())
        except (FileNotFoundError,ValueError) as e:
            return dict(status="blocked",reopen="restore registered calendar and verified files: "+str(e)[:120])
        if report["exclusions"]:
            return dict(status="blocked",reopen="resolve eligibility without selecting on outcomes",audit=report)
        return dict(status="registered",audit=report)
    if stage=="check":
        import review_binding
        parents=p["tasks"]
        binding=review_binding.audit(db,p["n"],parents)
        checked=[]
        recover=[]
        for task in parents:
            row=db.execute("select packet,result,status from tasks where id=?",(task,)).fetchone()
            if row[2]!="done":
                raise ValueError("unfinished parent")
            if task.startswith("H"):
                finding=json.loads(row[1]).get("finding","")
                if not finding or finding not in json.loads(row[0])["excerpt"]:
                    checked.append(task)
                if json.loads(row[1]).get("feature")=="none":
                    recover.append(json.loads(row[0])["source"])
            elif task.startswith("N.") and json.loads(row[1]).get("interpretation"):
                source_text=" ".join(json.loads(row[0]).get("facts",{}).values())
                if any(isinstance(v,str) and len(v)>45 and v in source_text for v in json.loads(row[1])["interpretation"].values()):
                    checked.append(task)
            elif task.startswith("N.") and json.loads(row[1]).get("status")=="blocked":
                checked.append(task)
        if binding=="quarantined":
            checked.append("review."+str(p["n"]))
        return dict(needs_review=checked,retrieve=sorted(set(recover)),acceptance=p["acceptance"],binding=binding)
    reg=json.loads(db.execute("select registration from experiments where id=?",(p["trial"],)).fetchone()[0])
    scoring=panel.score
    if reg.get("family")=="compose1":
        composition.validate(db,reg)
        scoring=composition.score
    if reg.get("role")=="risk":
        import risk
        if reg!=risk.register() or stage not in ("score","verify"):
            raise ValueError("risk registration drift")
        result=risk.run()
        if stage=="score":
            return result
        prior=json.loads(db.execute("select result from tasks where id=?",(p["parent"],)).fetchone()[0])
        if prior!=result:
            raise ValueError("risk replay mismatch")
        return dict(status="promising" if result["forecast_screen"] and result["portfolio_screen"] else "inconclusive",
                    trial=reg["id"],replay=formula.digest(result),gain=result["statistics"]["total"]["gain"])
    if stage=="diagnostics":
        import diagnostics
        result=diagnostics.attribute(reg)
        return dict(result,discovery=discovery.etf(reg,result))
    if stage=="score":
        return scoring(reg)
    original=json.loads(db.execute("select result from tasks where id=?",(p["parent"],)).fetchone()[0])
    audit=reference.verify(reg,original)
    if scoring(reg)!=original:
        raise ValueError("replay mismatch")
    return dict(status=original["status"],replay=audit,trial=p["trial"],stress=original["incremental_cagr"]["15"])


def record(db,key,p,r):
    source=p.get("source")
    if key.startswith("H"):
        if source and (r.get("feature","none")!="none" or re.search("result|interpretation|disposition",str(p.get("evidence")),re.I)):
            seed(db,source)
        return
    if key.startswith("D."):
        row=db.execute("select source from signals where id=?",(p["parent"],)).fetchone()
        if row:
            cycle=str(row[0]).removeprefix("cycle ")
            seed(db,db.execute("select source from history where cycle=?",(int(cycle),)).fetchone()[0] if cycle.isdigit() else "SPY")
        return
    if not key.startswith("N."):
        return
    stage=p["stage"]
    if stage in ("pair1","direction1","discovery1","discovery2","sources1"):
        return
    if stage in ("stock_pair","preopen","common_spreads","activity2","friday1","interpret1","calvol1","stockquote1","stockquote2","quotechoice1","downbeta1","active1","spytail1"):
        return
    if stage=="reviewed":
        reviewed.record(db,key,p,r)
        return
    if stage=="check":
        for item in r["retrieve"]:
            seed(db,item)
        db.execute("update checks set outcome=? where n=?",(json.dumps(r),p["n"]))
        return
    if stage=="diagnostics":
        reassess.store(db,p["trial"],r["discovery"])
        preopen.enqueue(db,add,key,p["trial"],r)
        return
    if stage in ("synthesis","source_rule","design"):
        if stage=="synthesis":
            explicit(db,key,p)
        trial=None
        if "formula" in r:
            fingerprint=formula.identity(r["formula"])
            trial=VERSION+"."+fingerprint[:16]
            if not db.execute("select 1 from experiments where id=?",(trial,)).fetchone():
                db.execute("insert into experiments values(?,?,?,?,null)",(trial,fingerprint,json.dumps(r),"data audit"))
                add(db,key+".A",key,"audit",source,dict(trial=trial))
        db.execute("insert or ignore into attempts values(?,?,?,?)",(key,p["evidence"],json.dumps(r),trial))
        reviewed.link(db)
        return
    trial=p["trial"]
    if stage=="audit" and r["status"]=="registered":
        add(db,key+".T",key,"score",source,dict(trial=trial))
    if stage=="score":
        add(db,key+".V",key,"verify",source,dict(trial=trial))
    if stage=="verify" and not trial.startswith("risk."):
        auxiliary(db,key,source,trial)
    status="verification" if stage=="score" else r["status"]
    db.execute("update experiments set status=?,result=case when ?='score' then ? else result end where id=?",
               (status,stage,json.dumps(r),trial))


def follow(db,n,rows):
    tasks=[r[0] for r in rows]
    if all(k.startswith("N.check") for k in tasks):
        return
    acceptance="Exact source match for historical extracts and identify unresolved input gates"
    db.execute("insert or ignore into checks values(?,?,?,null)",(n,json.dumps(tasks),acceptance))
    add(db,"N.check."+str(n),"review."+str(n),"check","review",dict(n=n,tasks=tasks,acceptance=acceptance))


def choose(db):
    priority_trials=[k for k,v in reassess.reports(db).items() if v["leads"] and not v["quarantine"]]
    n=db.execute("select count(*) from tasks where status='done' and id like 'N.%'").fetchone()[0]
    last=db.execute("select id from tasks where status='done' order by finished desc limit 1").fetchone()
    queue="""select t.* from tasks t join stages s using(id) where t.status='queued'
        order by case when s.stage='sources1' then -4 when s.stage='stock_pair' then -3
                      when s.stage='preopen' and json_extract(t.packet,'$.trial')
                         in (select value from json_each(?)) then -2
                      when s.stage='common_spreads' then -1
                      when s.stage in ('audit','score','verify','diagnostics') then 0
                      when s.stage in ('source_rule','design','reviewed','stock_pair','preopen','common_spreads') then 1
                      else 2 end,
          s.added + case when s.stage='check' then -900 else 0 end,t.rowid limit 1"""
    if n and n%5==0 and last and last[0].startswith("N."):
        if n%20==0:
            other=db.execute("select * from tasks where status='queued' and (id like 'D.%' or id like 'S1.%') order by rowid limit 1").fetchone()
            if other:
                return other
        return None
    return db.execute(queue,(json.dumps(priority_trials),)).fetchone()


def summary(db):
    import funnel
    counts=funnel.summarize(db)
    elapsed,cpu,retries,peak=db.execute("select sum(elapsed),sum(cpu),sum(cpu*(1-succeeded)),max(temp) from usage_log").fetchone()
    verified=sum(counts["verified_trials"].get(k,0) for k in ("risk","sector"))
    return dict(seconds=round(elapsed or 0),cpu_seconds=round(cpu or 0),retry_cpu=round(retries or 0),peak_sample=peak,
        verified_sector_risk_per_cpu_hour=round(verified*3600/cpu,3) if cpu else None,
        sources=db.execute("select count(*) from history").fetchone()[0],
        extracted_packets=db.execute("select count(*) from tasks where id like 'H%' and status='done'").fetchone()[0],
        sector_risk_candidates=db.execute("select count(*) from experiments").fetchone()[0],
        sector_risk_executable=db.execute("select count(*) from experiments where status not in ('blocked','data audit')").fetchone()[0],
        **counts,
        **reassess.summary(db),
        retry_seconds=db.execute("select round(sum(seconds)) from calls where success=0").fetchone()[0])
