"""Windows local research service. Run from the repository using micro/run.ps1."""
import collections
import hashlib
import html
import itertools
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import ctypes
import time
import urllib.request as http
import msvcrt
for variable in ("MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[variable]="1"
import ledger
import engine
import pathway
import catalog
import extraction
import review_binding
import eligibility
from thermal import Guard

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
STATE = ROOT/"micro/state"
STATE.mkdir(exist_ok=True)
guard = Guard(STATE)
PLAN = Path("MICRO_SIGNAL_RESEARCH_PLAN.md")
HISTORY = Path("research/replication_first")
MODEL = Path("D:/NemotronResearch")
URL = "http://127.0.0.1:18972"
db = sqlite3.connect(STATE/"lab.db", timeout=30)
db.row_factory = sqlite3.Row
db.executescript("""
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,priority INTEGER,packet TEXT,status TEXT DEFAULT 'queued',
 tries INTEGER DEFAULT 0, result TEXT,error TEXT, finished REAL);
CREATE TABLE IF NOT EXISTS calls(at REAL,task TEXT,seconds REAL,tokens INTEGER,success INTEGER);
CREATE TABLE IF NOT EXISTS reviews(n INTEGER PRIMARY KEY,report TEXT);
CREATE TABLE IF NOT EXISTS history(cycle INTEGER PRIMARY KEY,source TEXT,record TEXT);
CREATE TABLE IF NOT EXISTS settings(name TEXT PRIMARY KEY,value TEXT);
""")
catalog.initialize(db)

def get(key, default=""):
    row = db.execute("select value from settings where name=?",(key,)).fetchone()
    return row[0] if row else default

def put(key,value):
    with db:
        db.execute("insert or replace into settings values(?,?)",(key,str(value)))

def save(name,content):
    dest = STATE/name
    tmp = dest.with_suffix(".tmp"+str(os.getpid()))
    tmp.write_text(content,encoding="utf8")
    tmp.replace(dest)

def enqueue(key,priority,packet):
    db.execute("insert or ignore into tasks(id,priority,packet) values(?,?,?)",
               (key,priority,json.dumps(packet,allow_nan=False)))

def migrate():
    files = subprocess.check_output(["git","ls-files","--","research/replication_first/*",
        "researchlab/*","paperlab/*","tests/*","SIGNAL_RESEARCH_HANDOFF.txt"],text=True).splitlines()
    manifest = {}
    for file in files+[str(PLAN),"research/papers.json"]:
        p = Path(file)
        if p.suffix not in (".txt",".json",".jsonl",".py",".md") or re.search(
                "sealed|holdout|raw_|credential|202[45]",file,re.I):
            continue
        if p.is_file():
            manifest[file] = hashlib.sha256(p.read_bytes()).hexdigest()
    manifest[str(engine.SOURCE)] = engine.DIGEST
    records = [json.loads(s) for s in (HISTORY/"cycles.jsonl").read_bytes().splitlines()]
    assert [r["cycle"] for r in records] == list(range(1,len(records)+1)) and len(records)>=702
    with db:
        for row in records:
            key = row["cycle"]
            source = next(iter(row["evidence"]), "general").split("/")[0]
            original = json.dumps(row,ensure_ascii=False)
            db.execute("insert or ignore into history values(?,?,?)",(key,source,original))
            assert db.execute("select record from history where cycle=?",(key,)).fetchone()[0]==original
            priority = 1 if re.search("dividend_month|btc_hourly|baltic_dry|p172|friday_earnings",source) else 5
            text = row["findings"]
            for i,part in enumerate(extraction.chunks(text)):
                enqueue(f"H{key:04}.{i}",priority,dict(source=source,cycle=key,evidence=row["evidence"],
                    excerpt=part))
    save("manifest.json",json.dumps(manifest,indent=2))
    put("plan",manifest[str(PLAN)])
    save("RESEARCH_MANDATE.txt",PLAN.read_text(encoding="utf8"))
    save("MICRO_SIGNAL_DEFINITION.txt", """A micro-signal is a reproducible feature measurable by decision time that adds predictive information conditional on a specified baseline, horizon and population. A candidate may be useful for position sizing without standalone profits.
Use squared loss for conditional means, Brier loss and reliability for probabilities, QLIKE for variance, rank correlation for ordering and realized cost error for execution. Compare identical dates, audit effective sample size and uncertainty, and test incremental value against existing signals. Reused dates are exploratory. Only independently confirmed, executable net improvements can qualify for ranking.
""")
    print(len(manifest),"references,",len(records),"cycles")
    report()

def local(path,body=None):
    request = http.Request(URL+path, None if body is None else json.dumps(body).encode(),
                           {"Content-Type":"application/json"})
    with http.build_opener(http.ProxyHandler({}), NoRedirect()).open(request,timeout=900) as response:
        return json.load(response)

class NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self,*args):
        raise ValueError("Redirect denied")

last_inference_end = None

def ask(key,prompt,fields,choices=None):
    global last_inference_end
    if re.search(r"(?i)\b(?:sk-[\w-]{18,}|AKIA[A-Z0-9]{16}|(?:secret|api[_-]?key|authorization)\s*[:=])",prompt):
        raise ValueError("Sensitive packet")
    schema = {"type":"object","properties":{f:{"type":"string","minLength":1,"maxLength":180} for f in fields},
              "required":fields,"additionalProperties":False}
    for field,options in (choices or {}).items():
        schema["properties"][field] = {"type":"string","enum":options}
    start = time.time()
    tokens = success = 0
    try:
        limit = int(get("context","4096"))
        budget = min(2400,limit-800)
        prompt = "Use at most 15 words per field. Return only the requested JSON.\n"+prompt.encode()[:budget].decode(errors="ignore")
        if choices and len(prompt.encode()) > budget:
            raise ValueError("Evidence exceeds extraction context")
        if not choices and get("compact")==key:
            prompt = prompt[:max(450,len(prompt)//2)]
        # Limit sustained CPU duty even when the common instruction prefix is cached.
        if last_inference_end is not None:
            time.sleep(max(0, 1.5 - (time.monotonic() - last_inference_end)))
        result = local("/v1/chat/completions",dict(messages=[dict(role="user",content=prompt)],
            temperature=0,max_tokens=512,chat_template_kwargs={"enable_thinking":False},
            response_format={"type":"json_schema","json_schema":{"name":"reply","strict":True,"schema":schema}}))
        tokens = result["usage"]["completion_tokens"]
        if result["choices"][0].get("finish_reason")=="length":
            put("compact",key)
            raise ValueError("Output incomplete")
        parsed = json.loads(result["choices"][0]["message"]["content"])
        if set(parsed)!=set(fields) or not all(isinstance(v,str) and 0<len(v.strip())<=180 for v in parsed.values()):
            raise ValueError("Invalid fields")
        if any(parsed[k] not in options for k,options in (choices or {}).items()):
            raise ValueError("Invalid selection")
        if key.startswith("D."):
            import advisory_checks
            with db:
                advisory_checks.record_call(db,key,start,prompt,parsed)
        success = 1
        return parsed
    except http.HTTPError as exc:
        if exc.code in (400,413):
            put("compact",key)
        raise
    finally:
        last_inference_end = time.monotonic()
        with db:
            db.execute("insert into calls values(?,?,?,?,?)",(start,key,time.time()-start,tokens,success))

def benchmark():
    tests = [("Extract the number of forecasts from '47 forecasts'. Digits only.","47"),
        ("A confidence interval [-2,3] includes zero. Is a positive effect established? Answer yes or no.","no"),
        ("What does Python sum([2,3,5]) return? Digits only.","10"),
        ("Choose the method avoiding future leakage: chronological or shuffled. One word.","chronological")]
    for prompt,answer in tests:
        if ask("benchmark",prompt,["answer"])["answer"].strip().lower().strip(".") != answer:
            raise ValueError("Benchmark failed")
    put("benchmark","passed")

def perform(row):
    key = row["id"]
    packet = json.loads(row["packet"])
    if key.startswith("N."):
        ask.cancelled=guard.event.is_set
        return pathway.run(db,key,packet,ask)
    if key.startswith("D."):
        import advisory_checks
        task_prompt=advisory_checks.prompt(key,packet)
        return ask(key,task_prompt or "Design one distinct falsifiable micro-signal using this parent. Include timing, control and required data. No code. "+str(packet),
                   ["hypothesis","timing","control","data"])
    if key.startswith("H"):
        return extraction.extract(db,ask,key,packet)
    names = packet["names"]
    if packet["protocol"] != engine.PROTOCOL or packet["digest"] != engine.DIGEST:
        raise ValueError("Registration mismatch")
    result = engine.score(names)
    token=ledger.active.set(None)
    try:
        assert result == engine.score(names)
    finally:
        ledger.active.reset(token)
    note = ask(key,"Skeptic: identify one limitation and one falsification test. Reused SPY dates. No trading permissions. "+
               json.dumps([names,result]),["limitation","next_test"])
    return dict(metrics=result,**note)

def recover():
    with db:
        db.execute("update tasks set status=case when tries>=3 then 'failed' else 'queued' end,error='interrupted' where status='running'")

def enabled():
    return db.execute("select 1 from sqlite_master where name='stages'").fetchone() is not None

def next_task():
    if enabled():
        candidate=pathway.choose(db)
        if candidate:
            return candidate
    # Keep registered priorities and retry order. Rank by evidence type only,
    # independent of the direction or size of any reported effect.
    return db.execute("""
        SELECT * FROM tasks WHERE status='queued' and id not like 'N.%'
        ORDER BY priority, tries, CASE
            WHEN id NOT LIKE 'H%' THEN 0
            WHEN json_extract(packet,'$.evidence') LIKE '%/results.json%'
              OR json_extract(packet,'$.evidence') LIKE '%/interpretation.txt%' THEN 0
            WHEN json_extract(packet,'$.evidence') LIKE '%/disposition.txt%'
              OR json_extract(packet,'$.evidence') LIKE '%/verification.json%' THEN 1
            ELSE 2 END, id LIMIT 1
    """).fetchone() or db.execute("select * from tasks where status='queued' order by rowid limit 1").fetchone()

def step(handler=perform, row=None):
    if row is None:
        row = next_task()
    if not row:
        return False
    key = row["id"]
    with db:
        db.execute("update tasks set status='running',tries=tries+1 where id=?",(key,))
    try:
        from contextlib import nullcontext
        with ledger.capture(key) if handler is perform else nullcontext():
            result = json.dumps(handler(row),allow_nan=False)
    except Exception as exc:
        with db:
            if guard.event.is_set():
                db.execute("update tasks set status='queued',tries=tries-1,error='cooldown' where id=?",(key,))
            else:
                db.execute("update tasks set status=case when tries>=3 then 'failed' else 'queued' end,error=? where id=?",
                           (type(exc).__name__,key))
        raise
    with db:
        if handler is perform:
            if not key.startswith("N."):
                catalog.record(db,key,json.loads(row["packet"]),json.loads(result))
                if key.startswith("D."):
                    import advisory_checks
                    advisory_checks.inspect(db,key,json.loads(row["packet"]),json.loads(result))
            if enabled():
                pathway.record(db,key,json.loads(row["packet"]),json.loads(result))
        db.execute("update tasks set status='done',finished=?,result=?,error=null where id=?",(time.time(),result,key))
    return True

def register():
    with db:
        catalog.propose(db,enqueue)
        if enabled():
            import activity_queue
            activity_queue.refill(db,pathway.add)
            import friday_queue
            friday_queue.refill(db,pathway.add)
            import direction_pipeline
            direction_pipeline.refill(db,pathway.add)
            import pair_translation
            pair_translation.refill(db,pathway.add)
        for size in (1,2):
            for names in itertools.combinations(engine.RULES,size):
                enqueue("S1."+"+".join(names),10+size,dict(names=names,definitions=[engine.RULES[n] for n in names],
                    protocol=engine.PROTOCOL,digest=engine.DIGEST))
        if enabled():
            import discovery_v2, source_wave
            source_wave.refill(db,pathway.add)
            discovery_v2.refill(db,pathway.add)

def review_evidence(rows):
    lines = []
    for key, raw in rows:
        result = json.loads(raw)
        if key.startswith("N."):
            subset={k:result[k] for k in ("status","kind","sign","stress","reopen","needs_review") if k in result}
            if key.startswith("N.interpret1."):
                subset.update(correct=result["correct"],synthetic=result["synthetic"],promotion=False)
            if key.startswith("N.direction1."):
                subset.update({k:result[k] for k in ("metrics","correct","advice","reproduced","followup") if k in result})
            if key.startswith("N.pair1."):
                subset.update({k:result[k] for k in ("correlation","reproduced","advice","promotion") if k in result})
                if "comparisons" in result:
                    subset["screen"]={k:v["screen"] for k,v in result["comparisons"].items()}
                    subset["buffered_net"]={k:round(v["buffered"]["15"]["cagr"],5) for k,v in result["books"].items()}
            if key.startswith("N.sources1.") and "proposal" in result:
                proposal=result["proposal"]
                subset.update(sign=proposal["direction"],criterion=("signed peer wins >=.05 each year plus robustness gates" if key.startswith(("N.sources1.w05.","N.sources1.w05b.")) else "conditional rank IC >=.01 per year plus robustness gates" if key.startswith(("N.sources1.w03.","N.sources1.w04.")) else ">=1% lower MSE per period plus registered robustness gates"),model_check=proposal["falsification"][:110])
            if key.startswith(("N.discovery1.","N.discovery2.","N.sources1.")):
                subset.update({k:result[k] for k in ("anchor","partner","sign","pair","gains","verified") if k in result})
                if "scores" in result:
                    subset["gain"]={k:v["gain"] for k,v in result["scores"].items()}
                    if key.startswith(("N.sources1.w03.","N.sources1.w04.")):
                        subset["lower_rank_IC"]=subset.pop("gain")
                        metric="lag" if key.startswith("N.sources1.w04.") else "median_gamma"
                        subset[metric]={k:v[metric] for k,v in result["scores"].items()}
                    if key.startswith(("N.sources1.w05.","N.sources1.w05b.")):
                        subset["signed_peer_win"]=subset.pop("gain")
                        subset["activity"]={k:v["activity"] for k,v in result["scores"].items()}
                    if key.startswith("N.sources1.w02."):
                        subset["coverage_pass"]={k:v["coverage_ok"] for k,v in result["scores"].items()}
                        subset["note"]="Gain measures prediction only. Coverage measures usable rows."
            if key.startswith(("N.calvol1.","N.stockquote1.","N.stockquote2.","N.quotechoice1.","N.downbeta1.","N.active1.","N.spytail1.")):
                subset.update(correct=result["correct"],promotion=False,
                              metrics={k:result["metrics"][k] for k in ("gain","adjusted_p","passed")})
            if key.startswith(("N.reviewed.","N.friday1.")) and "metrics" in result:
                subset.update(role=result["role"],metrics=result["metrics"])
            if key=="N.common_spreads.1":
                subset.update(gross_only=True,metrics=result["metrics"])
            if key.endswith(".O1"):
                subset.update(trial=result["trial"],stress_cagr={k:round(v,5) for k,v in result["metrics"].items()})
            if key.startswith("N.stock_pair.") and "metrics" in result:
                m=result["metrics"]
                subset.update(dates=m["dates"],overlap=m["rank_overlap"],complementary=m["complementary"],
                    lower_ic={k:round(m[k]["bounds"][0],5) for k in ("momentum","proximity","vs_momentum","vs_proximity")})
            if key.startswith("N.activity2."):
                subset.update({k:result[k] for k in ("issues","gain","net_gap","operator","replication") if k in result})
            if "horizons" in result:
                subset.update(gain=result["horizons"]["5"]["gain"],stress=result["incremental_cagr"]["15"])
            if "statistics" in result and "total" in result["statistics"]:
                subset.update(qlike_gain=result["statistics"]["total"]["gain"],
                              forecast=result["forecast_screen"],portfolio=result["portfolio_screen"])
            if "interpretation" in result:
                subset["hypothesis"]=result["interpretation"].get("mechanism","unavailable")
            if "discovery" in result:
                d=result["discovery"]
                subset.update(kind=d["kind"],residual_ic=d["screen"]["mean"],leads=d["leads"],
                              added_ic=d["incremental_ic"],added_stress_cagr=d["incremental_cagr"])
            lines.append(key+" "+json.dumps(subset)[:310])
            continue
        if not key.startswith("H") or "finding" not in result:
            lines.append(key+" "+raw[:420])
            continue
        # The selected sentence is already contained in the original finding.
        feature = result.get("feature","none")
        label = result["stage"]
        if feature != "none":
            label += ", feature="+feature
        note = result.get("interpretation") or "needs review"
        lines.append(f"{key} [{label}] {result['finding']}\nHeadline: {note}")
    return "\n".join(lines)

def review():
    n = db.execute("select count(*) from tasks where status='done'").fetchone()[0]
    if not n or n%3 or db.execute("select 1 from reviews where n=?",(n,)).fetchone():
        return
    rows = db.execute("select id,result from tasks where status='done' order by finished desc,rowid desc limit 3").fetchall()
    if enabled():
        put("activity","review "+str(n))
        report()
    note = review_binding.review(rows,review_evidence,ask,db)
    weak = sum("none" == str(json.loads(r[1]).get("feature","")).strip().lower() for r in rows)
    policy = "Prioritize result-bearing evidence" if weak>=2 else "Retain registered criteria"
    with db:
        if weak>=2:
            db.execute("""update tasks set priority=4 where status='queued' and priority=5
                and (packet like '%INTERPRETATION%' or packet like '%RESULTS.json%')""")
        db.execute("insert into reviews values(?,?)",(n,json.dumps(dict(tasks=[r[0] for r in rows],policy=policy,**note))))
        if enabled():
            pathway.follow(db,n,rows)
    report()

def report():
    counts = dict(db.execute("select status,count(*) from tasks group by status"))
    stats = tuple(db.execute("select count(*),sum(success),round(sum(seconds)),sum(tokens) from calls").fetchone())
    memory = (ctypes.c_ulonglong*8)()
    memory[0] = ctypes.sizeof(memory)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    status = f"{get('activity')} | requested {get('mode','stopped')} | {counts}\nLocal calls, successful, seconds, output tokens {stats}. Cloud calls 0. Estimated requests displaced {stats[1] or 0}."
    status += f"\nFree RAM {memory[2]/2**30:.1f} GiB · CPU inference · 1 slot · context {get('context','pending')} · benchmark {get('benchmark','pending')}"
    condition, peak, margin = guard.sample()
    status += f"\nCPU {condition}, peak {peak} C, thermal margin {margin} C, 4 threads"
    if str(get("activity")).startswith("waiting for cool CPU"):
        target=120 if guard.marker.exists() else 30
        elapsed=int(time.monotonic()-guard.cool_since) if guard.cool_since is not None else 0
        status+=f"\n{time.strftime('%Y-%m-%d %H:%M:%S')} local | continuous cool time {elapsed}/{target}s | requires fresh samples, peak <=60 C and margin >=25 C"
    groups = collections.defaultdict(list)
    routing=eligibility.report(db) if enabled() else None
    diagnostics={r["id"] for r in routing["rows"] if r["tier"]==eligibility.WATCH} if routing else set()
    for row in db.execute("select * from tasks order by id"):
        key = row["id"]
        line = key+" "+row["status"]+" "+(row["result"] or row["error"] or "")
        if row["status"]=="failed":
            groups["FAILED_HYPOTHESES"].append("Technical failure "+line)
        if row["result"]:
            if key.startswith(("N.activity2.","N.discovery1.","N.discovery2.","N.sources1.")):
                groups["RESEARCH_PROGRESS"].append(line)
            if key.startswith("H"):
                groups["CYCLE_FINDINGS"].append(line)
                if json.loads(row["result"]).get("quality")=="needs review":
                    groups["EXTRACTION_REVIEW"].append(line)
            if key.startswith("D."):
                groups["RESEARCH_PROGRESS"].append(line)
            if key.startswith("S"):
                m = json.loads(row["result"])["metrics"]
                groups["SIGNAL_INTERACTIONS" if "+" in key else "RESEARCH_PROGRESS"].append(line)
                if key in diagnostics:
                    groups["SIGNAL_INTERACTIONS"].append("Marginal only. Original SPY screen missed. "+key)
                elif min(m["halves"])>0 and min(m.get("gain_over_each",{"solo":1}).values())>0:
                    if routing:
                        continue
                    groups["PROMISING_SIGNALS"].append("Exploratory only "+line)
                else:
                    groups["FAILED_HYPOTHESES"].append(line)
            elif re.search("missing|unavailable|blocked",line,re.I):
                groups["DATA_REQUIREMENTS"].append(line)
    groups["SIGNAL_CATALOGUE"] = catalog.render(db)
    groups["METHODOLOGY_REVIEWS"] = [str(r[0])+" "+r[1] for r in db.execute("select * from reviews order by n")]
    groups["RESEARCH_PROGRESS"].insert(0,status)
    groups["DATA_REQUIREMENTS"].insert(0,engine.PROTOCOL["limitations"])
    handoff = "Read MICRO_SIGNAL_RESEARCH_PLAN.md and MICRO_SIGNAL_IMPLEMENTATION_PROMPT.txt. Historical extracts are unverified proposals. "+status
    if enabled():
        progress=pathway.summary(db)
        leads=list(eligibility.lines(routing,eligibility.REPLICATE))
        groups["PROMISING_SIGNALS"].extend("Replication only | "+line for line in leads)
        groups["SIGNAL_CATALOGUE"].extend(groups["PROMISING_SIGNALS"])
        handoff+="\nEligibility v3, exploratory only. See ELIGIBILITY.md and ELIGIBILITY.json.\n"+str(routing["counts"])
        handoff+="\n"+"\n".join(leads)
        for r in routing["rows"]:
            if r["tier"]==eligibility.WATCH:
                handoff+="\nDiagnostic only "+r["id"]+" "+str(r.get("marginal_only",r.get("stress_cagr_change")))
        save("ELIGIBILITY.json",json.dumps(routing,indent=2,allow_nan=False))
        handoff+="\n"+"\n".join(k.replace("_"," ")+ " "+json.dumps(v) for k,v in progress.items())
        handoff+="\nSector and risk experiments (trial, disposition, role, gain)\n"+"\n".join(str(tuple(r)) for r in db.execute("select id,status,coalesce(json_extract(registration,'$.role'),'ranking'),coalesce(json_extract(result,'$.horizons.5.gain'),json_extract(result,'$.statistics.total.gain')) from experiments"))
        audit=pathway.proposal_audit.report(db)
        combined=db.execute("select status,result from tasks where id='N.common_spreads.1'").fetchone()
        if combined:
            handoff+="\nCommon-month gross spread audit (post-selection only) "+combined[0]
            if combined[0]=="done":
                handoff+=" "+str(json.loads(combined[1])["metrics"])
                save("COMMON_SPREADS.json",json.dumps(json.loads(combined[1]),indent=2))
        opening={trial:json.loads(raw) for trial,raw in db.execute(
            "select json_extract(packet,'$.trial'),result from tasks where status='done' and id like 'N.%.O1'")}
        save("PREOPEN.json",json.dumps(opening,indent=2))
        handoff+="\nPre-open sizing sensitivity replays completed "+str(len(opening))+" (see PREOPEN.json, no promotions)"
        pair=db.execute("select status,result from tasks where id='N.stock_pair.1'").fetchone()
        if pair:
            handoff+="\nStock complementarity (exploratory only) "+pair[0]
            if pair[0]=="done":
                # eligibility.report verifies the frozen correction digest before this point.
                correction=json.loads((STATE.parent/"stock_cash_v2_result.json").read_bytes())
                result=correction["pair"]
                handoff+=" corrected cash "+review_evidence([("N.stock_pair.1",json.dumps(result))])
                handoff+="\nSee STOCK_CASH_V2.md for all corrected stock screens. Q4 pair complementary "+str(correction["quarter"]["complementary"])
                save("STOCK_PAIR.json",json.dumps(result,indent=2))
        save("DISCOVERY_V2.json",json.dumps(pathway.reassess.reports(db),indent=2))
        handoff+="\nSee micro/DETECTION_V2.md and DISCOVERY_V2.json. Watchlist entries are exploratory only."
        save("SOURCE_AUDIT.json",json.dumps(audit,indent=2))
        studies=pathway.reviewed.report(db)
        save("REVIEWED_STUDIES.json",json.dumps(studies,indent=2))
        handoff+="\nOffline studies (replays, not new trials)"
        for item in studies:
            outcome=item["outcome"] or {}
            state="source drift" if item["source_drift"] else item["state"]
            handoff+="\n"+item["study"]+" "+state+" "+str(outcome.get("metrics",{}))
        handoff+="\nSource quarantine (retain numerical results only): "+str([k for k,v in audit.items() if v["issues"]])
        handoff+="\nLatest reviews and evidence checks\n"+"\n".join(str(tuple(r)) for r in db.execute("select n,acceptance,coalesce(outcome,'pending') from checks order by n desc limit 2"))
        handoff+="\nSee micro/IMPLEMENTATION.md and local TRIALS.json for protocols and results."
        save("TRIALS.json",json.dumps([dict(r) for r in db.execute("select * from experiments")],indent=2))
    save("RESEARCH_HANDOFF.txt",handoff)
    save("PROPOSALS.txt","\n".join(r[0]+" "+r[1] for r in db.execute("select id,proposal from discoveries")))
    save("CODEX_HANDOFF.txt",handoff+"\n"+"\n".join(groups["METHODOLOGY_REVIEWS"][-2:]+groups["PROMISING_SIGNALS"][-2:]))
    page = '<meta charset=utf-8><meta http-equiv=refresh content=60><style>body{max-width:980px;margin:40px auto;font:16px system-ui;color:#183043}pre{white-space:pre-wrap;background:#edf5f5;padding:16px}</style><h1>Micro-signal research</h1>'
    page += "<pre>"+html.escape(handoff)+"</pre><p>$10,000 · 50% / 30% / 20% drawdown limits</p>"
    page += "<pre>"+html.escape(str(dict(db.execute("select classification,count(*) from signals group by classification"))))+"</pre>"
    for name in "RESEARCH_PROGRESS CYCLE_FINDINGS EXTRACTION_REVIEW SIGNAL_CATALOGUE PROMISING_SIGNALS FAILED_HYPOTHESES SIGNAL_INTERACTIONS DATA_REQUIREMENTS METHODOLOGY_REVIEWS".split():
        save(name+".txt","\n".join(groups[name])+"\n")
        page += f"<h2>{name.replace('_',' ').title()} ({len(groups[name])})</h2><pre>"+html.escape("\n".join(groups[name][-5:]))+"</pre>"
    save("dashboard.html",page)
    print(status,flush=True)

def selftest():
    global db
    engine.verify()
    original = db
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    for row in original.execute("select sql from sqlite_master where type='table'"):
        db.execute(row[0])
    enqueue("test",1,{})
    def failure(row):
        raise TimeoutError()
    try:
        step(failure)
    except TimeoutError:
        pass
    assert db.execute("select status from tasks").fetchone()[0]=="queued"
    db.execute("update tasks set status='running'")
    recover()
    assert step(lambda row: {"ok":True}) and not step()
    db.close()
    db = original
    print("Synthetic, failure and interruption checks passed")

def serve():
    command = [str(MODEL/"runtime/llama-server.exe"),"-m",str(next(MODEL.glob("*00001*.gguf"))),
        "--offline","--host","127.0.0.1","--port","18972","-c","4096","-np","1",
        "-t","4","-tb","4","-b","64","--cache-prompt","--checkpoint-min-step","0",
        "--poll","0","--poll-batch","0","--no-repack","--cache-ram","0","--reasoning","off","--no-webui"]
    with (STATE/"server.log").open("ab") as log:
        server = subprocess.Popen(command,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW,
            env={k:v for k,v in os.environ.items() if k.upper() in ("SYSTEMROOT","PATH","TEMP","TMP","WINDIR","USERPROFILE")})
    guard.watch(server)
    try:
        return wait_for_model(server)
    except BaseException:
        if server.poll() is None:
            server.terminate()
        raise

def wait_for_model(server):
    for _ in range(300):
        if server.poll() is not None:
            raise RuntimeError("Local server exited. Inspect server.log")
        try:
            props = local("/props")
            context = int(props["default_generation_settings"]["n_ctx"])
            if context<3072 or "nemotron" not in str(props).lower():
                raise ValueError("Unexpected model or context")
            put("context",context)
            return server
        except OSError:
            time.sleep(2)
    server.terminate()
    raise TimeoutError("Model startup")

def wait_for_shutdown(server):
    while server.poll() is None:
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            put("activity","waiting for model shutdown")

def cpu_time(server):
    values=(ctypes.c_ulonglong*4)()
    if not ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(server._handle)),
            *(ctypes.byref(values,8*i) for i in range(4))):
        raise ctypes.WinError()
    return time.process_time()+(values[2]+values[3])/1e7

def measured(server,key,fn):
    at=time.time()
    cpu=cpu_time(server)
    success=False
    try:
        fn()
        success=True
    finally:
        with db:
            db.execute("insert into usage_log values(?,?,?,?,?,?)",
                       (at,key,time.time()-at,cpu_time(server)-cpu,guard.sample()[1],success))

def worker():
    with (STATE/"worker.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        put("pid",os.getpid())
        recover()
        server = None
        try:
            selftest()
            pathway.initialize(db)
            import advisory_checks
            with db:
                advisory_checks.backfill(db)
            failures = 0
            last_wait_report=0
            plan_next=True
            while get("mode")!="stop":
                if get("mode")=="pause":
                    put("activity","paused")
                    time.sleep(3)
                    continue
                if get("plan") != hashlib.sha256(PLAN.read_bytes()).hexdigest():
                    raise ValueError("Review plan and refresh migration")
                # Persist pending work before waiting on thermal readiness.
                # Only metadata is scheduled here. Scoring remains guarded.
                if plan_next and enabled():
                    import discovery_v2, source_wave
                    with db:
                        source_wave.refill(db,pathway.add)
                        discovery_v2.refill(db,pathway.add)
                    plan_next=False
                    if get("mode")!="run":
                        continue
                if not (MODEL/"ready").exists():
                    put("activity","waiting for verified weights")
                    time.sleep(10)
                    continue
                try:
                    if server is None or server.poll() is not None:
                        guard.close()
                        if not guard.ready():
                            activity = "waiting for cool CPU and fresh readings: "+guard.sample()[0]
                            if get("activity") != activity or time.monotonic()-last_wait_report>=60:
                                put("activity",activity)
                                report()
                                last_wait_report=time.monotonic()
                            time.sleep(2)
                            continue
                        put("activity","loading local model")
                        report()
                        server = serve()
                        put("activity","benchmarking")
                        benchmark()
                        report()
                    if get("mode")!="run":
                        continue
                    measured(server,"review",review)
                    if get("mode")!="run" or guard.event.is_set():
                        continue
                    register()
                    if get("mode")!="run":
                        continue
                    task = next_task()
                    if not task:
                        import paper_reader
                        if paper_reader.run_one(ask,guard,put,lambda key,fn: measured(server,key,fn)):
                            failures = 0
                            continue
                        put("activity","idle, inspect failures or add registered work")
                        report()
                        time.sleep(60)
                        continue
                    put("activity","running "+task[0])
                    report()
                    measured(server,task[0],lambda:step(row=task))
                    plan_next=task[0].startswith("N.discovery2.") and not task[0].endswith(".verify")
                    failures = 0
                    report()
                except Exception as exc:
                    if guard.event.is_set():
                        guard.close()
                        if server is not None:
                            wait_for_shutdown(server)
                        server = None
                        put("activity","cooldown "+guard.reason)
                        report()
                        continue
                    if get("activity")=="benchmarking" and server is not None:
                        server.terminate()
                        wait_for_shutdown(server)
                    failures += 1
                    put("activity","retry "+type(exc).__name__)
                    report()
                    if failures>=3:
                        raise
                    time.sleep(5)
        finally:
            guard.close()
            if server and server.poll() is None:
                server.terminate()
            put("pid","")
            put("activity","stopped")
            report()

if __name__=="__main__":
    command = sys.argv[1]
    if command=="init":
        selftest()
        migrate()
    elif command=="worker":
        worker()
    elif command in ("pause","stop","resume","start"):
        put("mode","run" if command in ("start","resume") else command)
    elif command=="status":
        report()
    elif command=="audit":
        print(extraction.audit(db))
    elif command=="search":
        for row in db.execute("select cycle,source,record from history where record like ?",
                              ("%"+sys.argv[2]+"%",)):
            print(row[0],row[1],json.loads(row[2])["findings"][:170])
    elif command=="test":
        selftest()
    else:
        raise ValueError(command)
