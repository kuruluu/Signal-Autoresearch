"""Data-only snapshot acquisition for the 2022 stock transfer."""
import json
import sys
from unittest.mock import patch
import quote_source as q

ROOT=q.CACHE.parent/'stock_quote_transfer_2022'
PIN='de3cd5df35ff147f60b3cee8de1136c445f75c2b9e851ab1883649482cf3b649'


def plan():
    raw=(ROOT/'plan.json').read_bytes()
    if q.src.digest(raw)!=PIN:
        raise ValueError('2022 schedule drift')
    p=json.loads(raw)
    for day,names in p['schedule'].items():
        if not '2022-01-03'<=day<='2022-12-30' or names!=sorted(set(names)) or not 1<=len(names)<=88:
            raise ValueError('invalid schedule')
    return p


def collect(check,fetch=False):
    p=plan()
    check()
    client=q.src.Alpaca() if fetch else None
    pins=[]
    quotes={}
    for i,(day,names) in enumerate(p['schedule'].items(),1):
        check()
        with patch.object(q,'SYMBOLS',names),patch.object(q,'CACHE',ROOT):
            quotes[day],h=q.snapshot(day,client)
        pins.append(h)
        if fetch and i%25==0:
            print(i,flush=True)
    digest=q.src.digest(''.join(pins).encode())
    path=ROOT/'digest.txt'
    if path.exists():
        if path.read_text()!=digest:
            raise ValueError('2022 snapshot drift')
    elif fetch:
        q.src.store(path,digest.encode())
    else:
        raise ValueError('missing acquisition')
    return p,quotes,digest


if __name__=='__main__':
    import translation
    print(collect(translation.idle_check(),sys.argv[1:]==['--fetch'])[2])
