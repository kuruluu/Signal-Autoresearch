"""Separate direction, amplitude and calibration on fixed forecast dates."""
import pc_spy as study
from pc_spy import pc,np,Path,publish,mh,csv,json

def fit(x,y):
    centered=x-x.mean()
    slope=float(centered@(y-y.mean())/(centered@centered))
    return slope,float(y.mean()-slope*x.mean())

def calibrate(t,x,y):
    rows=[]
    for i,day in enumerate(t):
        ix=t+11<day
        if ix.sum()<100:
            continue
        scale=np.clip(fit(x[ix],y[ix])[0],0,1)
        base=y[ix].mean()
        pred=base+scale*(x[i]-x[ix].mean())
        rows.append([day,scale,(base-y[i])**2,(pred-y[i])**2])
    return np.array(rows)

def summarize(x,y,rows):
    sq=float(x@x/len(x))
    product=float(2*x@y/len(x))
    np.testing.assert_allclose(sq-product,np.mean((x-y)**2)-np.mean(y*y),atol=1e-15)
    def gain(mat):
        return float(1-mat[:,3].mean()/mat[:,2].mean())
    return dict(forecast_square=sq,double_product=product,corr=float(np.corrcoef(x,y)[0,1]),
                slope=fit(x,y)[0],hit=float(np.mean(x*y>0)),always_long=float(np.mean(y>0)),
                balanced=float((np.mean(x[y>0]>0)+np.mean(x[y<0]<0))/2),
                calibrated_n=len(rows),calibrated_gain=gain(rows),
                halves=[gain(v) for v in np.array_split(rows,2)],
                zero_slope=int(sum(rows[:,1]==0)))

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
    rows=calibrate(t,x,y)
    changed=y.copy()
    changed[t+11>=t[300]]+=1
    alt=calibrate(t,x,changed)
    np.testing.assert_array_equal(alt[rows[:,0]<=t[300],1],rows[rows[:,0]<=t[300],1])
    ref=json.loads(Path(__file__).with_name('pc_spy_result.json').read_text())['results']
    cut=next(i for i,d in enumerate(days) if d>='2016')
    out={}
    for k,ix,sub in [('earlier',t<cut,rows[:,0]<cut),('later',t>=cut,rows[:,0]>=cut)]:
        rec=summarize(x[ix],y[ix],rows[sub])
        assert ix.sum()==ref[k]['n']
        np.testing.assert_allclose(rec['hit'],ref[k]['targets']['next_open']['direction'])
        np.testing.assert_allclose(np.mean((x[ix]-y[ix])**2),ref[k]['targets']['next_open']['rmse']**2)
        out[k]=rec
    check()
    publish(Path(__file__).with_name('pc_calibration_result.json'),dict(results=out,promotion=False))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
