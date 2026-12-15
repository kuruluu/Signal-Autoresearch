"""Bounded cached data-only requests for the registered quote experiment."""
import json
import sys
from unittest.mock import patch
import quote_source as q

ROOT=q.CACHE.parent/'dividend_quotes'
PIN='a451b78e90592c5322fc35a70af71f603845fdb0ca1a1f1644c7caf552093ae1'


def plan():
    raw=(ROOT/'plan.json').read_bytes()
    if q.src.digest(raw)!=PIN:
        raise ValueError('schedule drift')
    return json.loads(raw)


def collect(fetch=False):
    p=plan()
    client=q.src.Alpaca() if fetch else None
    pins=[]
    quotes={}
    for i,(day,names) in enumerate(p['schedule'].items()):
        if not '2023-01-03'<=day<='2023-12-29' or names!=sorted(set(names)) or len(names)>87:
            raise ValueError('bad schedule')
        with patch.object(q,'SYMBOLS',names),patch.object(q,'CACHE',ROOT):
            quotes[day],h=q.snapshot(day,client)
        pins.append(h)
        if fetch and (i==0 or (i+1)%25==0):
            print(i+1,'of',len(p['schedule']),flush=True)
    digest=q.src.digest(''.join(pins).encode())
    if digest!='c38adee0d81e1145b0ba8d24d10a73ca285fc67a6b41501070627541d57bcda4':
        raise ValueError('snapshot vintage mismatch')
    path=ROOT/'digest.txt'
    if path.exists():
        if path.read_text()!=digest:
            raise ValueError('quote drift')
    elif fetch:
        q.src.store(path,digest.encode())
    else:
        raise ValueError('incomplete acquisition')
    return p,quotes,digest


if __name__=='__main__':
    print(collect(sys.argv[1:]==['--fetch'])[2])
