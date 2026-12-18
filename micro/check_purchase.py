"""Offline Form 4 fixture and local cache verification. No quote retrieval."""
import json
import sys
import numpy as np
import source_purchase as m

def run():
    print(m.controls())
    assert m.wins(.05,.05)==0 and m.wins(.03,.05)==-1
    sample=json.loads(m.src.CACHE.read_text())
    assert m.digest(sample)==m.PIN
    events=sample['events']
    assert events==sorted(events)
    assert len(events)==len(set((d,c) for d,s,c in events))==484
    assert all('2022'<=d<'2024' for d,s,c in events)
    assert all(len({c for d,q,c in events if s==q})==1 for _,s,_ in events)
    days=[f'2023-{i:04}' for i in range(300)]
    dates=[days[251],days[258],days[264]]
    assert [m.bisect_right(days,d) for d in dates]==[252,259,265]
    # Midranks with and without ties must give identical distances.
    for a in (np.arange(8),np.array([1,1,3,4,4,6,8,9])):
        x=np.sign(a[:,None]-a).sum(1)/2
        y=np.array([(a<t).sum()+.5*(a==t).sum() for t in a])
        np.testing.assert_array_equal(x-x[0],y-y[0])
    if '--extract' in sys.argv:
        import translation
        check=translation.idle_check()
        check()
        assert m.digest(m.src.extract(check))==m.PIN
        check()
        print('24 pinned tables reproduced')
    print('484 distinct issuer dates, no symbol collisions, rank replay passed')

if __name__=='__main__':
    run()
