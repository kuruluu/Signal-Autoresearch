from baseline_power import np,rd,tr,rank,bounds,publish,json,KEYS,factors,weights,indices,LEVELS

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

    return a-a.mean((0,1)),pick


def run():
    check=tr.idle_check()
    check()
    w,ix=weights()
    iy=indices(np.random.default_rng(820),20000)
    u=np.zeros_like(w)
    np.add.at(u,(np.arange(len(iy))[:,None],iy),1/49)
    rng=np.random.default_rng(771)
    a,p=sample(rd.rp.load(check)[0],'early',rng,w,ix,check)
    b,q=sample(rd.ac.vintage.load(check)[2],'later',rng,w,ix,check)
    out={}
    family=np.zeros(1000,bool)
    for j,k in enumerate(KEYS):
        x=a[:,:,j].mean(1)[p]
        y=b[:,:,j].mean(1)[q]
        mu=(x.mean(1)+y.mean(1))/2
        critical=[]
        for i in range(0,len(x),50):
            check()
            noise=(x[i:i+50]@w.T+y[i:i+50]@u.T)/2-mu[i:i+50,None]
            critical.extend(-np.partition(-noise,165,axis=1)[:,165])
        limit=np.maximum.reduce([-x.mean(1),-y.mean(1),.02-mu,np.array(critical)-mu+1e-12])
        for d in (0,.02,.06):
            z=(x[0,ix].mean(1)+y[0,iy].mean(1))/2
            pv=6*(1+sum(z>=2*mu[0]+d-1e-12))/20001
            assert (d>limit[0])==bool(pv<=.05 and mu[0]+d>=.02 and min(x[0].mean(),y[0].mean())+d>0)
        family|=limit<0
        out[k]=dict(power=[float((limit<v).mean()) for v in LEVELS],threshold80=float(np.quantile(limit,.8)))
    check()
    publish(tr.HERE/'pool_control_result.json',dict(results=out,levels=LEVELS,family=float(family.mean()),promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
