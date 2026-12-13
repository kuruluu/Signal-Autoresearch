"""Point-in-time event ledger. No inference of membership from present tickers."""
from datetime import date
from collections import defaultdict
import math
import formula

FIELDS=("id","ticker","class","sector","listed","delisted","proceeds","mapping_verified",
        "active","halt","actions_verified","split","distribution","fund_index","leverage",
        "US","published","effective","session","close","volume","feed")


def screen(rows,days,kind,history=252,min_peers=5):
    if kind not in ("common","sector ETF") or sorted(set(days))!=days:
        raise ValueError("panel")
    if any(date.fromisoformat(d).year in (2024,2025) for d in days):
        raise ValueError("sealed")
    groups=defaultdict(list)
    exclusions=[]
    prior={}
    ledger=[]
    sessions=set(days)
    for r in rows:
        if set(r)!=set(FIELDS) or r["session"] not in sessions:
            raise ValueError("schema")
        groups[r["session"]].append(r)
    for i,d in enumerate(days):
        seen=set()
        peers=defaultdict(list)
        index=set()
        for r in sorted(groups[d],key=lambda r:r["id"]):
            k=r["id"]
            if k in seen:
                raise ValueError("duplicate identifier")
            seen.add(k)
            def exclude(reason):
                exclusions.append([d,k,reason])
            if not (r["published"]<=d+"T20:00:00" and r["effective"]<=d and r["listed"]<=d):
                exclude("late or unlisted")
                continue
            if r["delisted"] and r["delisted"]<=d:
                exclude("missing exit proceeds" if r["proceeds"] is None else "delisted")
                continue
            if not (r["mapping_verified"] and r["actions_verified"] and r["active"]
                    and not r["halt"] and r["US"] and r["class"]==kind and r["sector"]
                    and r["leverage"]==1 and r["feed"]=="sip"):
                exclude("classification, action, halt, mapping or feed")
                continue
            if not all(math.isfinite(r[v]) and r[v]>0 for v in ("volume","close","split")):
                exclude("invalid print")
                continue
            trail=prior.setdefault(k,[])
            if trail and trail[-1][0]!=i-1:
                trail.clear()
            trail.append((i,r["close"]*r["volume"]))
            if len(trail)<max(history,21) or r["close"]<5 or sum(v for _,v in trail[-21:-1])/20<1e6:
                exclude("history, price or liquidity")
                continue
            if kind=="sector ETF":
                if not r["fund_index"] or r["fund_index"] in index:
                    exclude("unknown or duplicate index")
                    continue
                index.add(r["fund_index"])
            peers[r["sector"] if kind=="common" else "sectors"].append(k)
        for k in prior.keys()-seen:
            exclude_missing=[d,k,"unexplained absence"]
            exclusions.append(exclude_missing)
        for sector,ids in peers.items():
            if len(ids)<min_peers:
                exclusions.extend([d,k,"too few peers"] for k in ids)
            else:
                ledger.append([d,sector,ids])
    return dict(eligibility=ledger,exclusions=exclusions,digest=formula.digest(rows))
