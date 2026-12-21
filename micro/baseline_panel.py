from ordered_reversal import np,rd,tr,rank,bounds,publish,json

KEYS=('reversal','momentum','low_vol','low_max','near_high','low_range')


def factors(c,vol,width):
    daily=c[:,1:]/c[:,:-1]-1
    return [-c[:,-1]/c[:,-6],c[:,-1]/c[:,0],-vol,-daily.max(1),
            c[:,-1]/c.max(1),-width]


def controls():
    c=np.ones((7,22))
    c[:,-1]+=np.arange(7)/100
    r=c[:,1:]/c[:,:-1]-1
    y=np.arange(7)
    for v,s in zip(factors(c,r.std(1),y),[-1,1,-1,-1,0,-1],strict=True):
        np.testing.assert_allclose(bounds(rank(v),y.astype(float)),[s,s],atol=1e-10)


def study(data,year,check):
    days,bars=data[:2]
    assert days[-1]<'2024'
    cells={}
    def observe(i,g,names,c,vol,y):
        values=factors(c,vol,rd.feature(names,bars,days,i))
        cells.setdefault(i,{})[g]=[bounds(rank(w),y) for w in values]
    audit=rd.audit(data,year,check,observe)
    assert audit==json.loads((tr.HERE/'range_downside_result.json').read_text())[str(year)]
    dates=sorted(cells)
    mat=np.array([[cells[i][g] for g in sorted(cells[i])] for i in dates])
    assert mat.shape==(49,11,6,2)
    m=[rd.ac.vintage.mature(days[i+6],days[-1]) for i in dates]
    out={}
    for j,k in enumerate(KEYS):
        check()
        a=mat[:,:,j,0]
        v=a.mean(1)
        halves=[float(h.mean()) for h in np.array_split(v,2)]
        worst=min(float(np.delete(a,h,axis=1).mean()) for h in range(11))
        mature=float(v[m].mean())
        rng=np.random.default_rng(819)
        hits=0
        for _ in range(20):
            ix=((rng.integers(49,size=(1000,13,1))+np.arange(4))%49).reshape(1000,-1)[:,:49]
            hits+=int(sum(v[ix].mean(1)>=2*v.mean()-1e-12))
        p=min(1.,12*(1+hits)/20001)
        out[k]=dict(bounds=mat[:,:,j].mean((0,1)).tolist(),halves=halves,worst=worst,mature=mature,
                    adjusted=p,passed=bool(v.mean()>=.02
                    and min(halves+[worst,mature])>0 and p<=.05))
    ref=json.loads((tr.HERE/'salience_blend_result.json').read_text())['early' if year==2022 else 'later']
    np.testing.assert_allclose(out['reversal']['bounds'],ref['baseline']['bounds'],atol=1e-12,rtol=0)
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    early=study(rd.rp.load(check)[0],2022,check)
    later=study(rd.ac.vintage.load(check)[2],2023,check)
    check()
    publish(tr.HERE/'baseline_panel_result.json',dict(early=early,later=later,promotion=False))
