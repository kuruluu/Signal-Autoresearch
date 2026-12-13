"""December 2022 static cohort. Audit availability without looking at returns."""
import collections
import json
import math
from pathlib import Path
import stock_source as src

SPY=Path("research/replication_first/baltic_dry_equity_audit/bdi_raw_inputs.json")
SPY_SHA="2bd0d92f26764ed8dfb206f00d9dcbf40a4b0a76b4985fb839b2363d1f2221b6"


def calendar():
    raw=SPY.read_bytes()
    if src.digest(raw)!=SPY_SHA:
        raise ValueError("wrong benchmark")
    return sorted(d for d in json.loads(raw)["opens"] if src.FIRST<=d<=src.LAST)


def usable(row):
    return row and all(math.isfinite(row[k]) and row[k]>0 for k in ("o","c","v"))


def eligibility(days,sectors,bars):
    excluded=collections.Counter()
    eligible={}
    history={symbol:collections.deque(maxlen=252) for symbol in sectors}
    for day in days:
        groups=collections.defaultdict(list)
        for symbol,sector in sectors.items():
            row=bars[symbol].get(day)
            q=history[symbol]
            if not usable(row):
                q.clear()
                reason="absent_or_invalid"
            else:
                q.append(row["c"]*row["v"])
                if len(q)<252:
                    reason="history"
                elif row["c"]<5:
                    reason="price"
                elif sum(list(q)[-21:-1])<20e6:
                    reason="liquidity"
                else:
                    reason=None
            if day<"2023-01-03":
                continue
            if reason:
                excluded[reason]+=1
            else:
                groups[sector].append(symbol)
        if day>="2023-01-03":
            eligible[day]={sector:names for sector,names in groups.items() if len(names)>=5}
            excluded["small_peer_group"]+=sum(len(v) for v in groups.values() if len(v)<5)
    return eligible,excluded


def load():
    sectors=src.roster()
    days=calendar()
    dates=set(days)
    bars={}
    events={}
    inputs=[]
    for group in src.groups(sectors):
        data,h=src.batch(group,"bars")
        inputs.append(h)
        for symbol in group:
            rows=data.get(symbol,[])
            panel={r["t"][:10]:r for r in rows}
            if len(panel)!=len(rows) or set(panel)-dates:
                raise ValueError("duplicate or unregistered session")
            bars[symbol]=panel
        records,h=src.batch(group,"actions")
        inputs.append(h)
        for kind,items in records.items():
            for item in items:
                key=(kind,item["id"])
                if key in events and events[key]!=item:
                    raise ValueError("action conflict")
                events[key]=item
    return sectors,days,bars,events,inputs


def audit(fetch_literal=False):
    sectors,days,bars,events,inputs=load()
    eligible,excluded=eligibility(days,sectors,bars)
    full={s for s,rows in bars.items() if len(rows)==len(days) and all(map(usable,rows.values()))}
    missing={s:[d for d in days if not usable(bars[s].get(d))] for s in sectors if s not in full}
    mapping={s for (kind,_),event in events.items() if kind=="name_changes"
             for s in (event.get("new_symbol"),event.get("old_symbol")) if s in sectors}
    compare=set(missing)|mapping
    differences={}
    client=src.Alpaca() if fetch_literal else None
    for group in src.groups(compare):
        literal,h=src.batch(group,"literal",client)
        inputs.append(h)
        for s in group:
            dates={r["t"][:10] for r in literal.get(s,[])}
            differences[s]=[len(set(bars[s])-dates),len(dates-set(bars[s]))]
    gaps=collections.Counter()
    exposures=0
    affected=set()
    for i,d in enumerate(days[:-6]):
        for names in eligible.get(d,{}).values():
            for s in names:
                exposures+=1
                for k,label in ((1,"entry"),(6,"exit")):
                    if not usable(bars[s].get(days[i+k])):
                        gaps[label]+=1
                        affected.add(s)
    counts=[sum(map(len,row.values())) for row in eligible.values()]
    assert sum(counts)+sum(excluded.values())==len(eligible)*len(sectors)
    private=dict(missing=missing,mapping=sorted(mapping),literal_differences=differences,
                 formation=eligible,unresolved=sorted(affected))
    result=dict(version="fixed-cohort-1",source=src.SHA,roster_sha=src.HASH,
        input_digest=src.digest(json.dumps(inputs).encode()),symbols=len(sectors),
        sectors=len(set(sectors.values())),start=days[0],end=days[-1],sessions=len(days),
        rows=sum(map(len,bars.values())),complete=len(full),empty=sum(not v for v in bars.values()),
        partial=len(missing)-sum(not v for v in bars.values()),
        action_counts=dict(collections.Counter(kind for kind,_ in events)),
        name_change_symbols=len(mapping),literal_checks=len(compare),
        literal_differences=sum(any(a) for a in differences.values()),
        formation_sessions=len(eligible),min_daily=min(counts),max_daily=max(counts),
        first_daily=counts[0],last_daily=counts[-1],excluded=dict(excluded),
        eligible_with_mature_clocks=exposures,gaps=dict(gaps),affected=len(affected),
        status="exploratory static cohort, no scoring",
        reopen="Verify issuer mappings, exits, sector changes, corporate action completeness and missing tradability before outcomes")
    return result,private


if __name__=="__main__":
    import sys
    result,local=audit("--fetch-literal" in sys.argv)
    path=src.ROOT/"eligibility.json"
    if path.exists():
        if json.loads(path.read_text())!=local:
            raise ValueError("eligibility drift")
    else:
        src.store(path,json.dumps(local,sort_keys=True).encode())
    print(json.dumps(result,indent=2))
