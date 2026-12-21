import pc_forecast as pc
from pc_forecast import np,Path,publish
import month_history as mh
import csv


def events(c):
    out=[]
    for sign in (1,-1):
        x=sign*c
        w=np.lib.stride_tricks.sliding_window_view(x,11)
        peaks=np.flatnonzero((w[:,5]>w[:,:5].max(1)) & (w[:,5]>w[:,6:].max(1)))+5
        for i,j in zip(peaks,peaks[1:]):
            low=x[i:j+1].min()
            if x[j]>x[i]:
                out.append((int(j+5),-sign,float((x[j]-low)/(x[i]-low))))
    return sorted(out)


def controls():
    c=np.array([1.]*5+[3]+[1.]*6+[5]+[2.]*5)
    assert events(c)==[(17,-1,2.)] and events(10-c)==[(17,1,2.)]
    assert not events(c[:-1])
    c[-1]=5
    assert not events(c)
    p=np.random.default_rng(819).integers(1,100,400)
    last={}
    ref=[]
    for t in range(10,len(p)):
        for sign in (1,-1):
            a=list(sign*p[:t+1])
            if a[-6]!=max(a[-11:]) or a[-11:].count(a[-6])!=1:
                continue
            i=last.get(sign)
            if i is not None and a[-6]>a[i]:
                lo=min(a[i:t-4])
                ref.append((t,-sign,(a[-6]-lo)/(a[i]-lo)))
            last[sign]=t-5
    assert ref==events(p) and len(ref)>10


def run():
    check=mh.tr.idle_check()
    check()
    days,o,d=mh.inputs()
    with Path('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert days==[r['date'] for r in rows] and days[-1]<'2024'
    c=np.array([float(r['close']) for r in rows])
    def ret(t):
        return (o[t+6]+sum(d[t+2:t+7]))/o[t+1]-1
    groups={'early':[],'later':[]}
    free=0
    for t,s,r in events(c):
        if t<free or t+6>=len(days) or days[t-5]<'2016'<=days[t+6]:
            continue
        assert r>1
        groups['early' if days[t]<'2016' else 'later'].append([s,s*ret(t-5),s*ret(t)])
        free=t+6
    out={}
    for k,a in groups.items():
        s,b,y=np.array(a).T
        sides=[y[s==j] for j in (-1,1)]
        counts=list(map(len,sides))
        means=[float(g.mean()) for g in sides+np.array_split(y,2)]
        out[k]=dict(counts=counts,impossible=float(b.mean()),confirmed=float(y.mean()),
                    sides_halves=means,screen=bool(y.mean()>.003 and min(counts)>=30 and min(means)>0))
    check()
    publish(Path(__file__).with_name('confirmed_pivot_result.json'),dict(results=out,promotion=False))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    run()
