from baseline_panel import np,rd,tr,rank,bounds,publish,json,KEYS,factors

LEVELS=[0,.01,.02,.04,.06,.08,.10]


def indices(rng,n):
    return ((rng.integers(49,size=(n,13,1))+np.arange(4))%49).reshape(n,-1)[:,:49]


def weights():
    ix=indices(np.random.default_rng(819),20000)
    w=np.zeros((len(ix),49))
    np.add.at(w,(np.arange(len(ix))[:,None],ix),1)
    return w/49,ix


def thresholds(a,m,w,ix,check):
    v=a.mean(2)
    mu=v.mean(1)
    halves=np.minimum(v[:,:25].mean(1),v[:,25:].mean(1))
    worst=(11*mu-a.mean(1).max(1))/10
    basic=np.maximum(.02-mu,-np.minimum.reduce([halves,worst,v[:,m].mean(1)]))
    critical=[]
    for i in range(0,len(v),50):
        check()
        b=v[i:i+50]
        centered=(b-b.mean(1)[:,None])@w.T
        critical.extend(-np.partition(-centered,82,axis=1)[:,82])
    limit=np.maximum(basic,np.array(critical)-mu+1e-12)
    for j in [0,len(v)-1]:
        for delta in [0,.02,.06]:
            z=v[j]+delta
            p=12*(1+sum(z[ix].mean(1)>=2*z.mean()-1e-12))/20001
            assert (delta>limit[j])==bool(delta>basic[j] and p<=.05)
    return np.column_stack([-mu,basic,limit])


def sample(data,key,rng,w,ix,check):
    days,bars=data[:2]
    assert days[-1]<'2024'
    cells={}
    def observe(i,g,names,c,vol,y):
        vals=factors(c,vol,rd.feature(names,bars,days,i))
        cells.setdefault(i,{})[g]=[bounds(rank(v),y)[0] for v in vals]
    year=2022 if key=='early' else 2023
    audit=rd.audit(data,year,check,observe)
    assert audit==json.loads((tr.HERE/'range_downside_result.json').read_text())[str(year)]
    dates=sorted(cells)
    a=np.array([[cells[i][g] for g in sorted(cells[i])] for i in dates])
    ref=json.loads((tr.HERE/'baseline_panel_result.json').read_text())[key]
    np.testing.assert_allclose(a.mean((0,1)),[ref[k]['bounds'][0] for k in KEYS],atol=1e-12)
    m=[rd.ac.vintage.mature(days[i+6],days[-1]) for i in dates]
    pick=indices(rng,1000)
    return {k:thresholds((a[:,:,j]-a[:,:,j].mean())[pick],m,w,ix,check)
            for j,k in enumerate(KEYS)}


def run():
    check=tr.idle_check()
    check()
    w,ix=weights()
    rng=np.random.default_rng(771)
    early=sample(rd.rp.load(check)[0],'early',rng,w,ix,check)
    later=sample(rd.ac.vintage.load(check)[2],'later',rng,w,ix,check)
    out={}
    for k in KEYS:
        joint=np.maximum(early[k],later[k])
        out[k]=dict(power=[float((joint[:,2]<v).mean()) for v in LEVELS],
                    threshold80=float(np.quantile(joint[:,2],.8)),
                    at02=(joint<.02).mean(0).tolist(),
                    sign_null=float((joint[:,0]<0).mean()))
    check()
    publish(tr.HERE/'baseline_power_result.json',dict(levels=LEVELS,results=out,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
