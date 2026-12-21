from adjacent_quote import collect,parse,tr,publish,json
from daily_quote import np,rows
import math


def vector(day,b):
    status,v=parse(day,b)
    if status!='ok':
        return None
    w,m,size=v
    r=b['last'][0]
    a,c=r['as'],r['bs']
    assert abs(w*m-10000*(r['ap']-r['bp'])/(r['ap']+r['bp']))<1e-9
    return (1.,math.log(10000/m),math.log(w*m),size,math.log1p(b['count']),abs(a-c)/(a+c))


def run():
    check=tr.idle_check()
    check()
    data,plan,blocks,audit=collect(check)
    assert audit==json.loads((tr.HERE/'adjacent_quote_result.json').read_text())
    panel={}
    for d,(day,names) in plan.items():
        for s in names:
            x=vector(d,blocks[d][s])
            y=vector(day,blocks[day][s])
            panel[day,s]=d,x,None if y is None else y[2]
    features,_=rows(data,panel,check)
    cutoff=list(plan.values())[25][0]
    valid=[(day,x,panel[day,s][2]) for (day,s),x in features.items() if panel[day,s][2] is not None]
    days,x,y=map(np.array,zip(*valid))
    t=days>=cutoff
    eligible=sum(day>=cutoff for day,s in features)
    cover=[eligible/1100,int(t.sum())/eligible]
    p=[]
    for k in (6,10):
        a=x[~t,:k]
        q,r=np.linalg.qr(a,mode='reduced')
        coef=np.linalg.solve(r,q.T@y[~t])
        np.testing.assert_allclose(coef,np.linalg.lstsq(a,y[~t],rcond=None)[0],atol=1e-9)
        p.append(x[t,:k]@coef)
    e=abs(np.exp(p)-np.exp(y[t]))
    def daily(errors,d):
        _,ix=np.unique(d,return_inverse=True)
        return np.array([np.bincount(ix,v)/np.bincount(ix) for v in errors])
    def gain(a):
        return float(1-a[1].sum()/a[0].sum())
    loss=daily(e,days[t])
    n=loss.shape[1]
    halves=list(map(gain,np.array_split(loss,2,axis=1)))
    diff=loss[0]-loss[1]
    omit=gain(loss[:,np.argsort(diff)[:-3]])
    keep=np.argsort(y[t],kind='stable')[:-math.ceil(.01*t.sum())]
    trim=gain(daily(e[:,keep],days[t][keep]))
    starts=np.random.default_rng(935).integers(n,size=(20000,(n+3)//4,1))
    ix=((starts+np.arange(4))%n).reshape(20000,-1)[:,:n]
    prob=(1+int(sum(diff[ix].mean(1)>=2*diff.mean())))/20001
    result=dict(train=int(sum(~t)),test=int(t.sum()),coverage=cover,dates=n,mae=loss.mean(1).tolist(),
                gain=gain(loss),halves=halves,omit=omit,trim=trim,p=prob,
                log_gain=gain(daily((np.array(p)-y[t])**2,days[t])),
                passed=bool(min(cover)>=.8 and n>=22 and gain(loss)>=.01 and min(halves+[omit,trim])>0 and prob<=.05),
                promotion=False)
    check()
    publish(tr.HERE/'adjacent_score_result.json',result)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
