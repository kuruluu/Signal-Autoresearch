import numpy as np
import source_chl as c

def sample(effect):
    rng=np.random.default_rng(512)
    rows=[]
    for m in range(1,13):
        for d in range(2,22):
            for s in range(10):
                x=[1.,*rng.normal(size=8)]
                y=x[1]+effect*x[-1]+rng.normal()
                rows.append((f'2022-{m:02}-{d:02}',f'2022-{m:02}-{d-1:02}',s,x,y))
    return rows

if __name__=='__main__':
    print(c.controls())
    for k in (0,1):
        rows=sample(k)
        a,b=[c.evaluate(rows,len(rows),alt) for alt in (False,True)]
        for j in a:
            np.testing.assert_allclose(a[j],b[j],atol=1e-8)
        assert (a['gain']>.3 and a['adjusted_p']<.05) if k else abs(a['gain'])<.01
        blocked=c.evaluate(rows,len(rows)*2,False)
        assert not blocked['coverage_ok'] and blocked['adjusted_p'] is None
        print(k,a['gain'])
    days=list(range(25))
    bars={'a':{i:dict(h=2,l=1,c=1.2,v=100) for i in days}}
    args=(days,bars,{}, {(23,'a'):(22,[1],2)})
    before=c.records(args,0,False,lambda:None)
    bars['a'][23]['h']=20000
    assert before and before==c.records(args,0,False,lambda:None)
