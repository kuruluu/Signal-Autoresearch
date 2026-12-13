"""Independent window and symbol audit. Does not score a return."""
import json
from collections import Counter
from pathlib import Path
import sys
import stock_coverage as coverage
import stock_source as src


def check_windows(days,sectors,bars,ledger):
    reasons={}
    gaps=Counter()
    for i,day in enumerate(days):
        if day<"2023-01-03":
            continue
        eligible=set()
        for s,sector in sectors.items():
            rows=bars[s]
            today=rows.get(day)
            if today is None or any(today[k]<=0 for k in ("c","o","v")):
                reason="absent_or_invalid"
            elif i<251 or any(d not in rows or min(rows[d]["o"],rows[d]["v"],rows[d]["c"])<=0
                              for d in days[i-251:i]):
                reason="history"
            elif today["c"]<5:
                reason="price"
            elif sum(rows[d]["c"]*rows[d]["v"] for d in days[i-20:i])<20000000:
                reason="liquidity"
            else:
                eligible.add(s)
                continue
            reasons.setdefault(day,{})[s]=reason
        counts=Counter(sectors[s] for s in eligible)
        assert min(counts.values())>=5
        assert eligible==set(sum(ledger[day].values(),[]))
        if i+6<len(days):
            for s in eligible:
                for label,k in (("entry",1),("exit",6)):
                    row=bars[s].get(days[i+k])
                    if row is None or min(row["o"],row["c"],row["v"])<=0:
                        gaps[label]+=1
    return reasons,dict(gaps)


def mapping_audit(sectors,bars,events,fetch):
    # Ignore the unrelated pre-2022-12 reuse of a ticker that itself changed
    # into a roster ticker before formation. Retain the collision in review.
    changes=[r for (kind,_),r in events.items() if kind=="name_changes"]
    pre={r["new_symbol"]:r for r in changes if r["process_date"]<=src.ASOF and r["new_symbol"] in sectors}
    post={r["old_symbol"]:r for r in changes if r["process_date"]>src.ASOF and r["old_symbol"] in sectors}
    collisions=[r for r in changes if r["old_symbol"] in sectors and r["process_date"]<=src.ASOF]
    aliases={r["old_symbol"] for r in pre.values()}|{r["new_symbol"] for r in post.values()}
    raw={}
    digests=[]
    client=src.Alpaca() if fetch else None
    for group in src.groups(aliases):
        blob,h=src.batch(group,"literal",client)
        digests.append(h)
        raw.update(blob)
    results={}
    for s in sorted(set(pre)|set(post)):
        before=s in pre
        action=pre[s] if before else post[s]
        alias=action["old_symbol" if before else "new_symbol"]
        literal={v["t"][:10]:v for v in raw.get(alias,[])}
        expected=[d for d in bars[s] if (d<action["process_date"])==before]
        shared=[d for d in expected if d in literal]
        disagree=[d for d in shared if any(literal[d][k]!=bars[s][d][k] for k in ("o","c","v"))]
        results[s]=dict(expected=len(expected),matched=len(shared)-len(disagree),different=len(disagree),
                        missing=len(expected)-len(shared),when_issued=alias.endswith(("WV","VV")))
    return results,len(collisions),digests


def fixtures():
    from datetime import date,timedelta
    days=[str(date(2022,4,26)+timedelta(days=i)) for i in range(270)]
    sectors={s:"peer" for s in "ABCDEF"}
    bars={s:{d:dict(c=10,o=10,v=100000) for d in days} for s in sectors}
    first,_=coverage.eligibility(days,sectors,bars)
    assert len(first[days[252]]["peer"])==6
    bars["A"][days[253]]["v"]=0
    bars["B"][days[253]]["c"]=1
    second,_=coverage.eligibility(days,sectors,bars)
    assert first[days[252]]==second[days[252]] and not second[days[253]]
    # Exactly 20 prior observations, regardless of today's volume.
    bars["C"][days[252]]["v"]=1
    last,_=coverage.eligibility(days,sectors,bars)
    assert "C" in last[days[252]]["peer"]


def run(fetch):
    fixtures()
    result,private=coverage.audit()
    sectors,days,bars,events,_=coverage.load()
    reasons,gaps=check_windows(days,sectors,bars,private["formation"])
    assert gaps==result["gaps"]
    assert Counter(r for day in reasons.values() for r in day.values())==Counter(result["excluded"])
    mapped,collisions,digests=mapping_audit(sectors,bars,events,fetch)
    result.update(alias_digest=src.digest(json.dumps(digests).encode()),alias_symbols=len(mapped),
                  preformation_symbol_collision_records=collisions,
                  alias_complete=sum(bool(v["expected"]) and v["expected"]==v["matched"] for v in mapped.values()),
                  zero_volume=sum(r["v"]==0 for rows in bars.values() for r in rows.values()),
                  no_bar=sum(len(days)-len(rows) for rows in bars.values()),
                  alias_totals={k:sum(v[k] for v in mapped.values()) for k in ("expected","matched","different","missing")})
    details=src.ROOT/"checks.json"
    raw=json.dumps(dict(reasons=reasons,mapping=mapped),sort_keys=True).encode()
    if details.exists():
        assert details.read_bytes()==raw
    else:
        src.store(details,raw)
    out=Path(__file__).with_name("stock_coverage_result.json")
    if out.exists():
        assert json.loads(out.read_text())==result
    else:
        out.write_text(json.dumps(result,indent=2)+"\n")
    print(result["alias_totals"],result["alias_complete"],result["zero_volume"],result["no_bar"])


if __name__=="__main__":
    run("--fetch-literal" in sys.argv)
