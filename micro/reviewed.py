"""Reviewed local studies. Replay exactly once per version and available input set."""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
STUDIES={
    "stocks.1":dict(role="stock ranking",sample="December 2022 cohort, Jan-Sep 2023",
        files=["STOCK_COVERAGE_V1.md","stock_coverage_result.json","STOCK_REVERSAL_V1.md",
               "stock_reversal_result.json","STOCK_REVERSAL_REPAIR.md","stock_reversal_repaired.json"],
        family="reversal",parents=["325","327","328","329"],variants=4,
        condition="Cash-flow and tradeability verification required for any portfolio test"),
    "liquidity.1":dict(role="quoted liquidity",sample="sector ETFs 2022-23, 09:35 ET",
        files=["LIQUIDITY_V1.md","liquidity_result.json"],family="volume",parents=["sector-transfer-1"],
        variants=2,condition="Quotes do not establish execution quality"),
    "selection.2":dict(role="selection audit",sample="sector-transfer-1, last 170 decisions",
        files=["SELECTION_V1.md","selection_results.json","SELECTION_V2.md","sign_results.json"],
        family="ensemble",parents=["high","reversal","skip"],variants=112,
        condition="One shared sample. Failed initial calibration. Replacement is a sensitivity check"),
}


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def manifest(study):
    spec=STUDIES[study]
    return dict(**spec,hashes={name:digest(HERE/name) for name in spec["files"]})


def init(db):
    db.execute("""create table if not exists reviewed_studies(
       study text primary key, registration text not null, state text not null,
       task text unique, outcome text)""")
    db.execute("""create table if not exists reviewed_links(
       study text, trial text, primary key(study,trial))""")


def link(db):
    for trial,raw in db.execute("select id,registration from experiments"):
        reg=json.loads(raw)
        for study,spec in STUDIES.items():
            if reg.get("kind") in [spec["family"],*spec["parents"]] or (
                    study=="liquidity.1" and reg.get("kind")=="pressure"):
                db.execute("insert or ignore into reviewed_links values(?,?)",(study,trial))


def plan(db,add):
    for study in STUDIES:
        row=db.execute("select registration,state,task from reviewed_studies where study=?",(study,)).fetchone()
        if row and row[1]!="blocked":
            continue
        try:
            spec=manifest(study)
        except FileNotFoundError:
            continue
        if row and json.loads(row[0])!=spec:
            continue
        if row:
            # Retry only when the specific missing local input is available.
            blocked=json.loads(db.execute("select outcome from reviewed_studies where study=?",(study,)).fetchone()[0])
            if not (HERE.parent/blocked["missing"]).is_file():
                continue
        task="N.reviewed."+study if not row else row[2]+".retry"
        db.execute("""insert into reviewed_studies values(?,?,'scheduled',?,null)
          on conflict(study) do update set state='scheduled',task=excluded.task""",
          (study,json.dumps(spec),task))
        add(db,task,row[2] if row else None,"reviewed",study,dict(spec=spec))
    link(db)


def verify(study,spec):
    if manifest(study)!=spec:
        raise ValueError("reviewed study changed")
    def read(name):
        return json.loads((HERE/name).read_bytes())
    if study=="stocks.1":
        import stock_reversal
        for repaired,filename in [(False,"stock_reversal_result.json"),(True,"stock_reversal_repaired.json")]:
            r=stock_reversal.run(repaired)
            if r!=read(filename):
                raise ValueError("stock replay")
        primary=r["tests"]["h5_step5"]
        metrics=dict(dates=primary["dates"],paired_ic_bounds=[v[1] for v in primary["sector"][1:]],
                     passes=primary["materiality"])
    elif study=="liquidity.1":
        import liquidity
        r=liquidity.run()
        if r!=read("liquidity_result.json"):
            raise ValueError("quote replay")
        metrics=dict(dates=r["dates"],mae_gain_bp=r["gain"],passes=r["passes"])
    elif study=="selection.2":
        import selection
        import block_sign
        old=selection.calculate()
        if old!=read("selection_results.json"):
            raise ValueError("ensemble replay")
        signed=selection.calculate(block_sign.test)
        saved=read("sign_results.json")
        if (signed["models"]!=old["models"] or signed["contrasts"]!=saved["p"]
            or block_sign.calibration()!=saved["controls"]):
            raise ValueError("selection repair")
        metrics=dict(dates=old["n"],min_adjusted_p=min(saved["p"].values()),
                     joint_stress_cagr=old["models"]["joint"]["ic_and_cagr"]["ridge"][1],
                     passes=False)
    else:
        raise ValueError("unregistered study")
    return dict(status="reproduced",role=spec["role"],metrics=metrics,limitation=spec["condition"])


def run(packet):
    try:
        return verify(packet["source"],packet["spec"])
    except FileNotFoundError as exc:
        if not exc.filename:
            raise
        relative=Path(exc.filename).resolve().relative_to(HERE.parent)
        return dict(status="blocked",missing=relative.as_posix(),reopen="restore pinned local input")


def record(db,key,p,r):
    changed=db.execute("""update reviewed_studies set state=?,outcome=?
        where study=? and task=? and state='scheduled'""",(r["status"],json.dumps(r),p["source"],key))
    if changed.rowcount!=1:
        raise ValueError("orphan replay")


def report(db):
    items=[]
    for name,spec,state,outcome in db.execute("select study,registration,state,outcome from reviewed_studies order by study"):
        trials=[r[0] for r in db.execute("select trial from reviewed_links where study=? order by trial",(name,))]
        parsed=json.loads(spec)
        try:
            drift=manifest(name)!=parsed
        except FileNotFoundError:
            drift=True
        items.append(dict(study=name,state=state,source_drift=drift,spec=parsed,
                          links=trials,outcome=json.loads(outcome) if outcome else None))
    return items
