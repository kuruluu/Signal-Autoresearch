"""Check frozen query completeness and replay available snapshots with no network."""
from datetime import date
from unittest.mock import patch
import dividend_quote_source as source
import dividend_quotes as score
import check_friday_quotes as fixtures


def verify():
    fixtures.controls()
    p=source.plan()
    assert len(p['pairs'])==1401 and len(p['schedule'])==243
    assert len(set((d,s) for d,_,_,s,_ in p['pairs']))==len(p['pairs'])
    requested={}
    for day,before,after,s,peer in p['pairs']:
        assert day in p['slots'] and before<day<after and s!=peer
        for d in (before,after):
            assert date.fromisoformat(d).year==2023
            requested.setdefault(d,set()).update((s,peer))
    assert {d:sorted(v) for d,v in requested.items()}==p['schedule']
    cached={}
    with patch.object(source.q,'CACHE',source.ROOT):
        for d,names in p['schedule'].items():
            if (source.ROOT/(d+'.json')).is_file():
                with patch.object(source.q,'SYMBOLS',names):
                    cached[d],_=source.q.snapshot(d)
    assert cached
    score.audit(cached,lambda:None)
    print(len(cached),'snapshot dates audited offline')


if __name__=='__main__':
    verify()
