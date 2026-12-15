"""Local stock data vintages. Never replace a frozen historical input."""
from datetime import date
import math
import stock_q4


def mature(exit_day,cutoff):
    return (date.fromisoformat(cutoff)-date.fromisoformat(exit_day)).days>=30


def additions(old,new,cutoff):
    before={(s,d):v for s,events in old.items() for d,v in events.items()}
    after={(s,d):v for s,events in new.items() for d,v in events.items() if d<=cutoff}
    if not before.items()<=after.items():
        raise ValueError("changed or lost original cash")
    delta={key:v for key,v in after.items() if key not in before}
    if not all(math.isfinite(v) and v>0 for v in delta.values()):
        raise ValueError("invalid addition")
    return delta


def load(check):
    check()
    old=stock_q4.sr.inputs(True)[0]
    full,audit=stock_q4.extension(check)
    cutoff=old[0][-1]
    if old[0]!=full[0][:len(old[0])] or cutoff!="2023-09-29" or full[0][-1]!="2023-12-29":
        raise ValueError("unexpected calendar")
    delta=additions(old[3],full[3],cutoff)
    if len(delta)!=85 or audit["prior_added"]!=85:
        raise ValueError("revision inventory drift")
    cash={s:dict(events) for s,events in old[3].items()}
    for (symbol,day),rate in delta.items():
        cash.setdefault(symbol,{})[day]=rate
    return old,(*old[:3],cash,old[4]),full,delta
