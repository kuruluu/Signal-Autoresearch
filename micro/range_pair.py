import pc_forecast
import spy_range_audit as audit
from spy_range_audit import sr,tr,np,csv
from publish_result import publish


def pair(a,b):
    assert len(a)==len(b)==5
    return [a.mean(),b.mean(),(a&b).mean()]


def controls():
    a=np.array([True,False,True,False,False])
    assert pair(a,a)==[.4,.4,.4]
    assert pair(a,np.roll(a,1))==[.4,.4,0.]
    sr.sc.controls()


def run():
    check=tr.idle_check()
    check()
    days,records=audit.build_records()
    dates,_,div=sr.mh.inputs()
    with open('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv') as f:
        rows=list(csv.DictReader(f))
    assert days==dates==[r['date'] for r in rows]
    c,h,l=np.array([[float(r[k]) for r in rows] for k in ('close','high','low')])
    down=c[1:]+div[1:]<c[:-1]
    wide=np.diff(h/l)>0
    x=[]
    for i,v,_ in records:
        z=pair(down[i-5:i],wide[i-5:i])
        count=sum(1 for j in range(i-4,i+1) if c[j]+div[j]<c[j-1] and h[j]*l[j-1]>h[j-1]*l[j])
        assert count/5==z[2]
        x.append([1.,*v,*z])
    x=np.array(x)
    y=np.array([r[2] for r in records])
    out={'earlier':[],'later':[]}
    for j,(i,_,target) in enumerate(records):
        if j%50==0:
            check()
        n=j-1
        if n<104 or days[i]<'2016'<=days[i+6]:
            continue
        assert records[n-1][0]+6<i<=records[n][0]+6
        p,b=sr.sc.forecast(x[:n],y[:n],x[j])
        loss=(target-p[:,0])**2
        z=target-p[:,1]
        q=np.expm1(z)-z
        out['earlier' if days[i]<'2016' else 'later'].append([*loss,q[0]-q[1],b,int(days[i][:4])])
    result={k:sr.summary(v) for k,v in out.items()}
    check()
    publish(tr.HERE/'range_pair_result.json',dict(results=result,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    run()
