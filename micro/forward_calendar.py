"""Provisional XNYS session schedule. No market prices or network requests."""
from datetime import date,datetime,timezone,timedelta
from functools import lru_cache
from pathlib import Path
import sys


@lru_cache(maxsize=12)
def schedule(first):
    start=date.fromisoformat(first)
    if start.year<2026:
        raise ValueError("invalid forward start")
    path=str(Path(__file__).resolve().parents[1]/".research-deps")
    if path not in sys.path:
        sys.path.append(path)
    import exchange_calendars as xc
    # Calendar metadata only. Restrict input lookbacks to sessions from 2026.
    cal=xc.get_calendar("XNYS",start=str(max(date(2026,1,1),start-timedelta(days=440))),
                        end=str(start+timedelta(days=1250)))
    before=cal.sessions[cal.sessions<first]
    future=cal.sessions[cal.sessions>=first][:801]
    if len(before)<253 or len(future)!=801 or str(future[0].date())!=first:
        raise ValueError("need 253 unsealed history sessions and a valid first open")
    opens=tuple(int(t.timestamp()) for t in cal.opens.loc[future])
    prior=[before[-1],*future[:-1]]
    cutoff=tuple(int(t.tz_localize("America/New_York").replace(hour=20).timestamp())
                 for t in prior[:800:5])
    if len(cutoff)!=160 or any(a>=b for a,b in zip(cutoff,opens[:800:5])):
        raise ValueError("decision calendar mismatch")
    return opens,cutoff,str(before[-253].date())


def validate(opens):
    if len(opens)!=801 or not all(type(t)==int and 0<t<10000000000 for t in opens):
        raise ValueError("invalid timestamps")
    first=datetime.fromtimestamp(opens[0],timezone.utc).date().isoformat()
    exact,cutoff,_=schedule(first)
    if tuple(opens)!=exact:
        raise ValueError("expected 801 consecutive XNYS opens")
    return cutoff
