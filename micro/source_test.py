"""Independent SPY risk transfers. No orders or external code."""
import csv
import math
import numpy as np
import spy_vix as sv

RULES={
 'rs':'Rogers-Satchell drift-insensitive intraday variance. Log five-day mean of log(H/O)*log(H/C)+log(L/O)*log(L/C). Tests path shape beyond range.',
 'har':'Corsi heterogeneous persistence. Daily component proxy log(max(squared latest dividend-adjusted open return,1e-12)). Tests transient shocks beyond weekly and longer averages.'}
PLAN="""SPY only after close, 2004-2023 viewed, every fifth session on existing grid.
Next open through five open returns, log mean square. Delay one session stress.
Positive conditional OLS coefficient. Baseline log MS close and open 5/21/63,
21-session return, log 5-day mean squared log range and prior session log VIX.
Drop missing VIX only (max 5%). Expanding 104 mature rows minimum. Exclude split straddlers.
Through 2015 and 2016-23 separately require >=300 forecasts each, >=1% MSE reduction,
positive median coefficient, both halves, every year deletion, best five removed,
positive delay gain and centered one-sided circular block p x4 <= .05 (2 ideas x2 eras,
5000 draws, block 8, seed 911). Within-wave only. No trading, costs NA.
Pass requires fresh confirmation, instrument stress and separately registered net ledger test."""

def feature(k,prices,r,i):
    if k=='har':
        return math.log(max(r[i]**2,1e-12))
    o,h,l,c=prices[i-4:i+1].T
    return math.log(np.mean(np.log(h/o)*np.log(h/c)+np.log(l/o)*np.log(l/c)))

def controls():
    rng=np.random.default_rng(920)
    z=rng.normal(size=(2000,256)).cumsum(1)/16
    checks=[]
    for drift in (0,1):
        path=z+drift*np.arange(1,257)/256
        h=np.maximum(0,path.max(1))
        l=np.minimum(0,path.min(1))
        c=path[:,-1]
        checks.append([float((h*(h-c)+l*(l-c)).mean()),float((c*c).mean())])
    assert abs(checks[0][0]-checks[1][0])<.1 and checks[1][1]>1.7
    a=list(rng.normal(size=22))
    x=[]
    for i in range(2500):
        x.append([np.mean(a[-n:]) for n in (1,5,22)])
        a.append(np.array(x[-1])@[.35,.3,.2]+rng.normal())
    b=np.linalg.lstsq(x,a[22:],rcond=None)[0]
    assert max(abs(b-[.35,.3,.2]))<.13
    return dict(rs_vs_squared=checks,har=b.tolist())

def inputs(k,delay,replay):
    days,records=sv.audit.build_records()
    dates,o,d=sv.audit.sr.mh.inputs()
    assert dates==days and max(days)<'2024'
    with open('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv') as f:
        rows=list(csv.DictReader(f))
    assert [row['date'] for row in rows]==list(days)
    prices=np.array([[float(row[j]) for j in ('open','high','low','close')] for row in rows])
    r=np.r_[0,(np.diff(o)+np.asarray(d)[1:])/o[:-1]]
    v=sv.source()
    sample=[]
    missing=0
    for i,x,target in records:
        if days[i-1]<'2004' or i+6+delay>=len(days):
            continue
        lag=sv.lag(days,i,v)
        if lag is None:
            missing+=1
            continue
        y=math.log(np.mean(r[i+2+delay:i+7+delay]**2))
        if not delay:
            assert abs(y-target)<1e-9
        if replay:
            if k=='rs':
                vals=[]
                for op,h,l,c in prices[i-4:i+1]:
                    u,w,b=map(math.log,(h/op,l/op,c/op))
                    vals.append(u*(u-b)+w*(w-b))
                f=math.log(sum(vals)/5)
            else:
                f=2*math.log(max(abs((o[i]+d[i])/o[i-1]-1),1e-6))
        else:
            f=feature(k,prices,r,i)
        sample.append([i,y,*x,lag,f])
    assert missing<=.05*(missing+len(sample))
    return days,np.array(sample),missing

def predict(a,delay,replay,check):
    t,y=a[:,:2].T
    for j,i in enumerate(t):
        if j%80==0:
            check()
        n=int(np.searchsorted(t+6+delay,i))
        if n<104:
            continue
        assert t[n-1]+6+delay<i<=t[n]+6+delay
        losses=[]
        for x in (a[:,2:-1],a[:,2:]):
            if replay:
                z,_,b=sv.audit.estimate(x[:n],y[:n],x[j])
            else:
                b=np.linalg.lstsq(np.column_stack((np.ones(n),x[:n])),y[:n],rcond=None)[0]
                z=b[0]+x[j]@b[1:]
            losses.append((y[j]-z)**2)
        yield int(i),[*losses,b[-1]]

def run(k,replay,check):
    result={}
    for delay in (0,1):
        days,a,missing=inputs(k,delay,replay)
        out={'early':[],'late':[]}
        for i,row in predict(a,delay,replay,check):
            if not days[i]<'2016'<=days[i+6+delay]:
                out['early' if days[i]<'2016' else 'late'].append((days[i],[*row[:2],0,row[-1]]))
        for era,rows in out.items():
            s=sv.summary(rows)
            if delay:
                result[era]['delayed']=s['gain']
            else:
                result[era]={j:v for j,v in s.items() if j not in ('passes','qlike')}
                result[era].update(missing=missing,adjusted_p=min(1,2*s['adjusted_p']))
    for s in result.values():
        s['passed']=bool(s['n']>=300 and s['gain']>=.01 and s['adjusted_p']<=.05 and
                         min(*s['halves'],s['worst'],s['omit_five'],s['slope'],s['delayed'])>0)
    return result
