"""Independent scalar audit of sector formulas, entitlements and rank tests."""
import math
import statistics as st
import panel


def value(x,s,i):
    c=s["close"]
    r=lambda k:c[i]/c[i-k]
    if x=="intermediate12":
        return c[i-126]/c[i-252]
    if x=="day_reversal":
        return r(1)
    if x=="defensive60":
        return st.pstdev(c[j]/c[j-1] for j in range(i-59,i+1))
    if x=="high":
        return c[i]/max(c[i-251:i+1])
    if x=="skip":
        return c[i-21]/c[i-126]
    if x=="reversal":
        return -r(5)
    if x=="momentum":
        return r(126)
    if x=="volume":
        return s["dollar"][i]/st.mean(s["dollar"][i-19:i+1])
    if x=="risk":
        return st.pstdev(c[j]/c[j-1] for j in range(i-19,i+1))
    raise ValueError(x)


def rank(a):
    return [(sum(v<x for v in a)+.5*a.count(x))/len(a)-.5 for x in a]


def verify(reg,result):
    p,d,o,c,events,inputs,_,_=panel.panel()
    series=[{k:v[:,j].tolist() for k,v in inputs.items()} for j in range(9)]
    records=[]
    for i in range(next(k for k,day in enumerate(d) if day.startswith("2019")),len(d)-21,5):
        def col(name):
            return [value(name,s,i) for s in series]
        kind=reg["kind"]
        if reg.get("family")=="compose1":
            import composition
            x=[composition.scalar(reg,s["close"],i) for s in series]
        elif kind in ("pressure","liquidity","strength"):
            a=col("skip") if kind=="strength" else [-v for v in col("reversal")]
            b=col("volume" if kind=="pressure" else "risk")
            x=[u*v for u,v in zip(rank(a),rank(b))]
        else:
            x=col(kind)
        y=[]
        for j in range(9):
            cash=sum(rate for day in d[i+2:i+7] for asset,_,rate in events.get(day,[]) if asset==j)
            y.append((o[i+6,j]+cash)/o[i+1,j]-1)
        rho=lambda a:st.correlation(rank(a),rank(y))
        records.append((reg["sign"]*rho(x),rho(col("momentum"))))
    ic,base=map(st.mean,zip(*records))
    if len(records)!=result["dates"] or max(abs(ic-result["horizons"]["5"]["ic"]),
            abs(ic-base-result["horizons"]["5"]["gain"]))>1e-10:
        raise ValueError("independent IC mismatch")
    return dict(primary_ic=ic,paired_gain=ic-base,dates=len(records))
