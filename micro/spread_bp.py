from daily_quote import np,rd,tr,publish,audit,prior,rows,score,json


def predict(x,y,t):
    b=np.linalg.lstsq(x[~t],y[~t],rcond=None)[0]
    p=np.exp(x[t]@b)
    return np.array([p,p*np.exp(y[~t]-x[~t]@b).mean()])


def daily(d,e):
    dates,ix=np.unique(d,return_inverse=True)
    return dates,np.array([np.bincount(ix,v)/np.bincount(ix) for v in e])


def study(data,source,key,check):
    _,sample=rows(data,audit.reconstruct(check,source),check)
    ref=json.loads((tr.HERE/'daily_quote_result.json').read_text())[key]['forecast']
    assert score(sample)==ref
    d,x,y=map(np.asarray,zip(*sample[0]))
    t=d>='07-01'
    p=[]
    for k in (6,10):
        pred=predict(x[:,:k],y,t)
        np.testing.assert_array_equal(pred,predict(x[:,:k],np.where(t,np.nan,y),t))
        p.append(pred)
    actual=np.exp(y[t])
    keep=np.ones(len(actual),bool)
    keep[np.argsort(-actual,kind='stable')[:int(np.ceil(.01*len(actual)))]]=False
    out={}
    for i,name in enumerate(('mae','mse')):
        check()
        e=abs(np.array(p)[:,i,:]-actual)**(i+1)
        dates,loss=daily(d[t],e)
        _,trim=daily(d[t][keep],e[:,keep])
        n=len(dates)
        assert n==ref['dates']
        diff=loss[0]-loss[1]
        starts=np.random.default_rng(935).integers(n,size=(5000,(n+9)//10,1))
        ix=((starts+np.arange(10))%n).reshape(5000,-1)[:,:n]
        adj=min(1.,4*(1+int(sum(diff[ix].mean(1)>=2*diff.mean())))/5001)
        def gain(a):
            return float(1-a[1].sum()/a[0].sum())
        g=gain(loss)
        quarters=[gain(loss[:,m]) for m in (dates<'10-01',dates>='10-01')]
        omit=gain(loss[:,np.argsort(diff)[:-5]])
        out[name]=dict(error_bp=(loss.mean(1)**(1/(i+1))).tolist(),gain=g,quarters=quarters,
            trimmed=gain(trim),omit=omit,adjusted=adj,passed=bool(g>=.01 and min(quarters+[gain(trim),omit])>0
            and adj<=.05 and n>=70 and min(ref['coverage'])>=.8))
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    np.testing.assert_allclose(predict(np.ones((3,1)),np.log([1.,4.,8.]),np.array([False,False,True])),[[2],[2.5]])
    check=tr.idle_check()
    check()
    early=study(rd.rp.load(check)[0],prior,'early',check)
    later=study(rd.ac.vintage.load(check)[2],audit.src,'later',check)
    check()
    publish(tr.HERE/'spread_bp_result.json',dict(early=early,later=later,promotion=False))
