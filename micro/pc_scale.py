"""Post-view scale attribution and prequential magnitude forecasts."""
from pc_calibration import pc,np,Path,publish,mh,csv,json


def risk(t,x,y,s):
    design=np.column_stack([np.ones(len(x)),s,abs(x)])
    target=abs(y)
    rows=[]
    for i,day in enumerate(t):
        n=np.searchsorted(t,day-11)
        if n<100:
            continue
        losses=[]
        for k in (2,3):
            a=design[:n,:k]
            coef=np.linalg.lstsq(a,target[:n],rcond=None)[0]
            pred=max(0.,design[i,:k]@coef)
            alt=design[i,:k]@np.linalg.solve(a.T@a,a.T@target[:n])
            assert abs(pred-max(0.,alt))<1e-9
            losses.append((target[i]-pred)**2)
        rows.append([day,*losses])
    return np.array(rows)


def gain(a):
    return float(1-a[:,2].sum()/a[:,1].sum())


def controls():
    rng=np.random.default_rng(819)
    t=np.arange(800)*10
    x,s,e=rng.uniform(.01,.02,(3,len(t)))
    assert gain(risk(t,x,s+e,s))<.01
    assert gain(risk(t,x,s+e+2*x,s))>.6
    y=s+e
    a=risk(t,x,y,s)
    y[399]+=1
    b=risk(t,x,y,s)
    np.testing.assert_array_equal(a[a[:,0]==4000],b[b[:,0]==4000])


def audit(x,y,s):
    corr=lambda a,b: float(np.corrcoef(a,b)[0,1])
    high=np.argsort(-s,kind='stable')[:int(np.ceil(len(s)*.05))]
    z=(x-x.mean())*(y-y.mean())/(len(x)*x.std()*y.std())
    assert abs(z.sum()-corr(x,y))<1e-12
    return dict(n=len(x),high=len(high),raw=corr(x,y),scaled=corr(x/s,y/s),
                contribution=float(z[high].sum()),remaining=corr(np.delete(x,high),np.delete(y,high)))


def run():
    check=mh.tr.idle_check()
    check()
    days,o,div=mh.inputs()
    raw=Path('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv').read_bytes()
    assert mh.sha256(raw).hexdigest()=='d4284f173a1c43960b8e7ab8109a529e5ce113e015baa454548247b6018c4174'
    c=np.array([float(r['close']) for r in csv.DictReader(raw.decode().splitlines())])
    assert days[-1]<'2024'
    t=np.array([i for i in range(420,len(days)-11,10) if not days[i]<'2016'<=days[i+11]])
    x=[]
    for i in t:
        if i%100==20:
            check()
        x.append(pc.predict(c[:i+1],i)[0][-1]/c[i]-1)
    x=np.array(x)
    y=np.array([(o[i+11]+sum(div[i+2:i+12]))/o[i+1]-1 for i in t])
    s=np.array([np.diff(np.log(c[i-20:i+1])).std(ddof=1) for i in t])
    assert min(s)>0
    check()
    rows=risk(t,x,y,s)
    ref=json.loads(Path(__file__).with_name('pc_calibration_result.json').read_text())['results']
    cut=next(i for i,d in enumerate(days) if d>='2016')
    out={}
    for k,ix,sub in [('earlier',t<cut,rows[:,0]<cut),('later',t>=cut,rows[:,0]>=cut)]:
        rec=audit(x[ix],y[ix],s[ix])
        assert abs(rec['raw']-ref[k]['corr'])<1e-12
        a=rows[sub]
        assert len(a)==ref[k]['calibrated_n']
        halves=[gain(h) for h in np.array_split(a,2)]
        rec.update(risk_n=len(a),gain=gain(a),halves=halves,screen=gain(a)>=.01 and min(halves)>0)
        out[k]=rec
    check()
    publish(Path(__file__).with_name('pc_scale_result.json'),dict(results=out,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    run()
