"""Frozen exploratory sector extension. No downloads or broker interface."""
import hashlib
import json
import sys
from pathlib import Path
import ledger
import numpy as np
import engine
import formula as f

DATA = Path("research/data")
BARS = "783d8b862ccf92aa24df856d881caba1c445e7dd55e006e77d5b2dcb7d9ce9ed"
DIV = "437140e7764a5cd2f9e92e63834f9c120e722cc6bfc5a8a47f896535c8157c1d"
SEED = 31751
PROTOCOL = dict(version="sector-transfer-1",seed=SEED,
    universe="fixed retrospective XLB XLE XLF XLI XLK XLP XLU XLV XLY",
    eligibility="all nine, 252 sessions, close >= $5, prior 20 mean dollar volume >= $1M, no missing prints. Block incomplete study",
    inputs={"close":"raw regular close","volume":"regular shares","dollar":"close x volume"},
    release="assume all daily inputs available at 20:00 ET session t, revisions unknown",
    entry="t+1 raw open proxy",exit="t+6 raw open proxy",target="peer-relative arithmetic total return",
    role="ranking",decision="20:00 ET every fifth XNYS session starting first 2019 session",
    sample="2017-18 warmup/development, 2019-23 reused exploratory, exclude incomplete delayed/20d labels",
    baseline="126-session momentum, top three, alphabetic ties",
    alternatives="top three retaining incumbents in top four, equal nine, continuous SPY, 90% SPY",
    costs="0/5/15bp all-in per side, delayed 15bp t+2, no loans, no idle yield, T+2, whole shares",
    inference="1/5/20 sessions, 2000 circular draws of 8 decisions, primary paired IC vs momentum. Bonferroni 9 expressions x 2 signs x 3 horizons. Secondary analyses descriptive",
    gate="primary adjusted p<=.05, IC gain >=.02, positive halves and >=1pp stress excess CAGR vs momentum and basket as fill uncertainty cushion",
    limitations="unknown historical availability, holdings overlap, halts and execution. Daily marks, no ranking or orders",
    data=[BARS,DIV,engine.DIGEST])


def panel():
    for path in (".",".research-deps"):
        if path not in sys.path:
            sys.path.append(path)
    from researchlab import p06_sector as p
    days,o,c,events=p.inputs(DATA)
    bars=p.load(DATA/"p06_sector_feasibility_bars.json",BARS)
    spy=p.load(engine.SOURCE,engine.DIGEST)
    if days!=sorted(d for d in spy["opens"] if d>="2017") or days[-1]>"2023-12-31":
        raise ValueError("calendar mismatch")
    v=np.array([[r["v"] for r in bars[s][-len(days):]] for s in p.SYMBOLS],float).T
    div=np.zeros_like(c)
    for i,d in enumerate(days):
        for a,pay,rate in events.get(d,()):
            div[i,a]+=rate
    return p,days,o,c,events,dict(close=c,volume=v,dollar=c*v),div.cumsum(0),spy


def audit(data):
    p,days,o,c,events,x,*_=data
    adv=np.lib.stride_tricks.sliding_window_view(x["dollar"],20,axis=0).mean(-1)
    bad=np.argwhere((c[20:]<5)|(adv[:-1]<1e6))
    return dict(start=days[0],end=days[-1],sessions=len(days),peers=p.SYMBOLS,
                exclusions=[[days[i+20],p.SYMBOLS[j]] for i,j in bad],
                minimum_close=float(c.min()),minimum_adv=float(adv.min()))


def corr(x,y):
    a,b=f.ranks(x),f.ranks(y)
    den=np.sqrt((a*a).sum(1)*(b*b).sum(1))
    if (den==0).any():
        raise ValueError("constant date")
    return (a*b).sum(1)/den


def interval(gain):
    rng=np.random.default_rng(SEED)
    n=len(gain)
    start=rng.integers(n,size=(2000,(n+7)//8))
    idx=((start[:,:,None]+np.arange(8))%n).reshape(2000,-1)[:,:n]
    boot=gain[idx].mean(1)
    return dict(gain=float(gain.mean()),ci=np.quantile(boot,[.025,.975]).tolist(),
                halves=[float(a.mean()) for a in np.array_split(gain,2)],
                adjusted_p=min(1.,54*(1+int((boot>=2*gain.mean()).sum()))/2001))


def labels(o,div,t,h):
    i=t+1
    return (o[i+h]+div[i+h]-div[i])/o[i]-1


@ledger.automatic
def portfolio(data,t,x,bps,band=False,delay=0,basket=False,*,marks=None,label='panel'):
    p,days,o,c,events,*_=data
    plans={}
    keep=[]
    for i,row in zip(t,x):
        order=np.argsort(-row,kind="stable").tolist()
        keep=[j for j in keep if j in order[:4]] if band else []
        keep=(keep+[j for j in order if j not in keep])[:3]
        plans[int(i+1+delay)]=np.array(keep)
    end=t[-1]+6+delay
    if basket:
        plans={i:np.arange(9) for i in plans}
    cost=bps/10000
    cash=10000.
    shares=[0]*9
    curve=[cash]
    unsettled={}
    turnover=0.
    weights=[]
    from bisect import bisect_right
    h=ledger.book(data,f"{label}-{bps}bp-delay{delay}",cost)
    for i in range(min(plans),end+1):
        if h: h.day(i)
        for j,pay,rate in events.get(days[i],()):
            when=bisect_right(days,pay)
            unsettled[when]=unsettled.get(when,0.)+rate*shares[j]
        cash+=unsettled.pop(i,0.)
        if i in plans:
            target=[int(curve[-1]/len(plans[i])/c[i-1,j]) if j in plans[i] else 0 for j in range(9)]
        if i==end:
            target=[0]*9
        for j in range(9):
            sold=max(0,shares[j]-target[j])
            if h and sold: h.order(i,j,-sold,o[i,j])
            shares[j]-=sold
            amount=float(o[i,j])*sold
            turnover+=amount
            unsettled[i+2]=unsettled.get(i+2,0.)+amount*(1-cost)
        for j in range(9):
            unit=float(o[i,j])*(1+cost)
            bought=min(target[j]-shares[j],int(cash//unit))
            cash-=bought*unit
            if h and bought: h.order(i,j,bought,o[i,j])
            shares[j]+=bought
            turnover+=bought*float(o[i,j])
        if cash<0 or min(shares)<0:
            raise ValueError("unfunded")
        curve.append(float(cash+sum(unsettled.values())+sum(shares*c[i])))
        weights.append(cash/curve[-1])
    if p is not None and bps==15 and not delay and not band and not basket:
        _,check=p.replay(days[:end],o,c,events,plans,cost,True)
        np.testing.assert_allclose(curve[:-1],check,rtol=1e-10)
    if h: h.finish(curve[-1])
    if marks is not None:
        marks.extend(curve)
    return dict(cagr=float((curve[-1]/10000)**(252/(len(curve)-2))-1),
        drawdown=float((1-curve/np.maximum.accumulate(curve)).max()),turnover=turnover,
        fees=turnover*cost,ending=curve[-1],cash=float(np.mean(weights)))


@ledger.automatic
def spy_hold(data,t,weight):
    days,spy=data[1],data[-1]
    ds=days[t[0]+1:t[-1]+7]
    prices=np.array([spy["opens"][day] for day in ds])
    n=int(10000*weight/(prices[0]*1.0005))
    curve=10000+n*(prices-prices[0]*1.0005+np.cumsum([0]+[spy["dividends"].get(d,0) for d in ds[1:]]))
    curve[-1]-=prices[-1]*n*.0005
    ledger.spy(ds,prices,spy,n,.0005,curve[-1])
    return dict(open_mark_cagr=float((curve[-1]/10000)**(252/(len(ds)-1))-1),
                drawdown=float((1-curve/np.maximum.accumulate(curve)).max()))


def score(reg):
    data=panel()
    if audit(data)["exclusions"] or reg["protocol"]!=PROTOCOL:
        raise ValueError("eligibility or protocol drift")
    p,days,o,c,events,inputs,div,spy=data
    t=np.arange(next(i for i,d in enumerate(days) if d>="2019"),len(days)-21,5)
    clock=np.broadcast_to(np.arange(len(c))[:,None],c.shape)
    def feature(tree):
        a,available,w=f.compute(tree,inputs,dict.fromkeys(inputs,clock))
        if w>t[0]:
            raise ValueError("history")
        return a[t]
    x=reg["sign"]*feature(reg["formula"])
    base=feature(f.expression("momentum"))
    results={}
    for h in (5,1,20):
        y=labels(o,div,t,h)
        ic=corr(x,y)
        gain=ic-corr(base,y)
        buckets=np.take_along_axis(y,np.argsort(x,axis=1,kind="stable"),axis=1).reshape(len(t),3,3).mean(2)
        results[str(h)]=dict(ic=float(ic.mean()),bucket_means=buckets.mean(0).tolist(),
            top_loss_rate=float((buckets[:,-1]<0).mean()),blocks=len(t)//8,
            annual={year:float(gain[[days[i][:4]==year for i in t]].mean()) for year in map(str,range(2019,2024))},
            leave_one_peer=[float(corr(np.delete(x,j,1),np.delete(y,j,1)).mean()) for j in range(9)],
            max_date_influence=float(np.max(abs(gain-gain.mean()))/(len(t)-1)),**interval(gain))
    books={}
    for name,a in [("candidate",x),("momentum",base),("basket",base),("band",x)]:
        books[name]={str(b)+("late" if delay else ""):portfolio(data,t,a,b,name=="band",delay,name=="basket",label=name)
                     for b,delay in [(0,0),(5,0),(15,0),(15,1)]}
    edge={k:books["candidate"][k]["cagr"]-books["momentum"][k]["cagr"] for k in books["candidate"]}
    primary=results["5"]
    promising=(primary["adjusted_p"]<=.05 and primary["gain"]>=.02 and min(primary["halves"])>0
               and edge["15"]>=.01 and books["candidate"]["15"]["cagr"]>=books["basket"]["15"]["cagr"]+.01)
    return dict(status="promising" if promising else "unsupported" if primary["ci"][1]<.02 else "inconclusive",
                first=days[t[0]],last=days[t[-1]],dates=len(t),ties=sum(int(len(set(r))<9) for r in x),
                horizons=results,books=books,incremental_cagr=edge,spy=spy_hold(data,t,1),matched=spy_hold(data,t,.9),
                controls={name:float(corr(feature(f.expression(name)),labels(o,div,t,5)).mean())
                          for name in ("risk","volume","skip","reversal","momentum")})
