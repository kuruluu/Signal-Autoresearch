"""Outcome-free upper bound for an issuer recurrence transfer of SSRN 2128127.
Within each frozen annual roster, require prior qualifying disclosure on a
different date in previous 30 calendar days. Exclude January to avoid left
truncation. Never equate issuer recurrence to a single insider's trading
duration. Apply existing minimum sizes before matching or inspecting labels.
"""
import json
from datetime import date
from source_purchase_v2 import PIN,src,digest

def candidates(events):
    previous={}
    for d,_,issuer in sorted(events):
        day=date.fromisoformat(d)
        key=(day.year,issuer)
        prior=previous.get(key)
        if prior and day.month>1 and 0<(day-prior).days<=30:
            yield d,issuer
        previous[key]=day

def run():
    x=[('2022-01-02','A',1),('2022-02-01','A',1),('2022-02-01','A',1),
       ('2022-02-02','B',2),('2022-03-04','A',1)]
    assert list(candidates(x))==[('2022-02-01',1)]
    archive=json.loads(src.CACHE.read_text())
    assert digest(archive)==PIN
    out=dict(digest=PIN,promotion=False)
    for year in ('2022','2023'):
        rows=[(d,i) for d,i in candidates(archive['events']) if d.startswith(year)]
        n=len(rows)
        issuers=len({i for _,i in rows})
        dates=len({d for d,_ in rows})
        out[year]=dict(events=n,issuers=issuers,dates=dates,
                       blocked=n<75 or issuers<40 or dates<50)
    return out

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
