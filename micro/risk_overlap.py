from baseline_panel import np,rd,tr,rank,bounds,publish,json,KEYS,factors,controls
from common_2021 import structure
from itertools import product


def lower(pair):
    mid=pair.mean(2)
    norms=np.linalg.norm(mid-mid.mean(0),axis=0)
    width=np.linalg.norm((pair[:,:,1]-pair[:,:,0])/2,axis=0)
    assert (width>=0).all()
    if (norms<=width).any():
        return -1.
    angle=np.arccos(np.clip(np.corrcoef(mid.T)[0,1],-1.,1.))
    return float(np.cos(min(np.pi,angle+np.arcsin(width/norms).sum())))


def test():
    controls()
    a=np.random.default_rng(819).normal(size=(4,2))
    p=np.stack([a-.1,a+.1],axis=2)
    bound=lower(p)
    for bits in product([0,1],repeat=8):
        q=np.where(np.array(bits).reshape(4,2),p[:,:,0],p[:,:,1])
        assert np.corrcoef(q.T)[0,1]>=bound-1e-12
    assert lower(np.zeros_like(p))==-1.


def study(data,year,check):
    days,bars=data[:2]
    assert days[-1]<'2024'
    cells={}
    gram=[]
    def observe(i,g,names,c,vol,y):
        w=np.array([rank(v) for v in factors(c,vol,rd.feature(names,bars,days,i))])
        gram.append(w@w.T)
        cells.setdefault(i,{})[g]=[bounds(v,y) for v in w]
    audit=rd.audit(data,year,check,observe)
    assert audit==json.loads((tr.HERE/'range_downside_result.json').read_text())[str(year)]
    mat=np.array([[cells[i][g] for g in sorted(cells[i])] for i in sorted(cells)])
    assert mat.shape==(49,11,6,2)
    ref=json.loads((tr.HERE/'baseline_panel_result.json').read_text())['early' if year==2022 else 'later']
    np.testing.assert_allclose(mat.mean((0,1)),[ref[k]['bounds'] for k in KEYS],atol=1e-12)
    v=mat.mean(1)
    pair=v[:,[2,5]]
    assert np.all(pair[:,:,0]<=pair[:,:,1]+1e-12)
    return dict(weights=structure(np.mean(gram,axis=0)),scores=structure(np.corrcoef(v.mean(2).T)),
                lower=lower(pair),worst=min(lower(np.delete(pair,i,axis=0)) for i in range(len(v))))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    test()
    check=tr.idle_check()
    check()
    early=study(rd.rp.load(check)[0],2022,check)
    later=study(rd.ac.vintage.load(check)[2],2023,check)
    check()
    publish(tr.HERE/'risk_overlap_result.json',dict(early=early,later=later,keys=KEYS,promotion=False))
