"""Calendar, identifier and cash checks before scoring the 2022 cohort."""
from collections import Counter,defaultdict
import math
import json
import stock_reversal as sr
import range_2022_source as src
import translation as tr

PIN="325b729ce9469db2e12cbcb48dc68598e6f8172c1de7c215298395a1dd6c3995"


def load(check):
    sectors,days,bars,events,h=src.load(check)
    assert h==PIN and len(days)==503 and days[252]=="2022-01-03"
    aliases={}
    for (k,_),r in events.items():
        if k=="name_changes" and r["old_symbol"] in sectors and src.src.ASOF<r["process_date"]<=days[-1]:
            assert r["old_cusip"] and r["old_cusip"]==r["new_cusip"]
            assert r["new_symbol"] not in sectors and r["new_symbol"] not in aliases
            aliases[r["new_symbol"]]=(r["old_symbol"],r["process_date"])
    assert len(aliases)==7
    mapped={}
    reasons=Counter()
    for key,r in events.items():
        if key[0]=="name_changes":
            continue
        s=r.get("symbol") or r.get("acquiree_symbol") or r.get("source_symbol")
        d=r.get("ex_date") or r.get("effective_date")
        if not d or d>days[-1] or d<days[0]:
            continue
        if s in aliases:
            old,when=aliases[s]
            if d<when:
                reasons["before_successor"]+=1
                continue
            s=old
            reasons["successor"]+=1
        if s in sectors:
            mapped[key]=dict(r,symbol=s)
    cash,events=sr.actions(sectors,mapped)
    reasons["missing_sessions"]=sum(len(days)-len(b) for b in bars.values())
    reasons["incomplete_names"]=sum(len(b)!=len(days) for b in bars.values())
    for table in bars.values():
        for row in table.values():
            if not (all(math.isfinite(row[k]) and row[k]>0 for k in ("o","h","l","c","v"))
                    and row["l"]<=min(row["o"],row["c"])<=max(row["o"],row["c"])<=row["h"]):
                raise ValueError("OHLCV error")
    eligible={}
    for i in range(252,len(days)-6,5):
        if i%50==2:
            check()
        g=defaultdict(list)
        for s,sector in sectors.items():
            b=bars[s]
            d=days[i]
            if any(t not in b for t in days[i-251:i+1]):
                reasons["history"]+=1
            elif b[d]["c"]<5 or sum(b[t]["c"]*b[t]["v"] for t in days[i-20:i])<20e6:
                reasons["price_or_volume"]+=1
            elif any(days[i-21]<t<=d and posted<=d for t,posted,_ in events.get(s,())):
                reasons["structural"]+=1
            else:
                g[sector].append(s)
        assert len(g)==11 and min(map(len,g.values()))>=5
        eligible[d]=dict(g)
    report=dict(digest=h,dates=len(eligible),symbols=len(sectors),renames=len(aliases),
                cash=sum(map(len,cash.values())),counts=dict(reasons))
    return (days,bars,eligible,cash,events),report


if __name__=="__main__":
    _,report=load(tr.idle_check())
    path=tr.HERE/"range_2022_panel_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2)+"\n")
    print(report)
