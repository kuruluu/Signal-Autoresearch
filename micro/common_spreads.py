"""Matched-month descriptive audit. No strategy promotion or data downloads."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import reviewed

ROOT=reviewed.HERE.parent/"research"/"replication_first"
ARCHIVE=ROOT/"p63_archive/liquid.parquet"
PIN="62b41ba952b1744d52e22e7be23fa9e197ce38bd315fdf4bf7ea8e32ec8645db"
NAMES={"02":"Mom6m","105":"CustomerMomentum","121":"AssetGrowth","123":"GP","135":"ShareIss1Y"}
ALL=(*NAMES,"04","148")
KEY="N.common_spreads.1"

def folder(k):
    return ROOT/f"p{k}_liquid_001"

def spec():
    files=[Path(__file__),reviewed.HERE/"COMMON_SPREADS.md"]
    files.extend(folder(k)/f for k in ALL for f in ("registration.json","results.json"))
    return {p.relative_to(reviewed.HERE.parent).as_posix():reviewed.digest(p) for p in files}

def enqueue(db,add):
    add(db,KEY,None,"common_spreads","liquid_screen",dict(spec=spec()))

def load():
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()!=PIN:
        raise ValueError("unrecognized archive")
    sys.path.append(str(reviewed.HERE.parent/".research-deps"))
    import pyarrow as pa
    import pyarrow.parquet as pq
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    table=pq.read_table(ARCHIVE,columns=["signalname","port","date","ret"],
        filters=[("signalname","in",list(NAMES.values())),("port","==","LS")],
        use_threads=False,pre_buffer=False)
    series={k:{} for k in NAMES.values()}
    for row in table.to_pylist():
        month=str(row["date"])[:7]
        group=series[row["signalname"]]
        if month>"2022-12" or month in group:
            raise ValueError("calendar drift")
        group[month]=row["ret"]
    def window(name,start):
        months=np.arange(start,"2023-01",dtype="datetime64[M]").astype(str)
        values=np.asarray([series[name][m] for m in months],dtype=float)/100
        if not np.isfinite(values).all():
            raise ValueError("incomplete spread")
        return values
    for k in ALL:
        result=json.loads((folder(k)/"results.json").read_bytes())
        passed=result["gate"] if k in ("04","105") else result["advance"]
        if passed!=(k in NAMES):
            raise ValueError("parent gate drift")
        if not passed:
            continue
        reg=json.loads((folder(k)/"registration.json").read_bytes())
        start="2009-01" if k=="105" else reg["windows"]["later"][0]
        expected=result if k=="105" else result["windows"]["later"]
        values=window(NAMES[k],start)
        if len(values)!=expected["n"] or abs(values.mean()*12-expected["annual_mean"])>1e-10:
            raise ValueError("later period mismatch "+k)
    return np.column_stack([window(name,"2013-05") for name in NAMES.values()])

def books(x):
    total=x.sum(axis=-1,keepdims=True)
    return np.concatenate([total/5,(total-x)/4],axis=-1)

def ratios(x):
    vol=x.std(axis=-2,ddof=1)
    if (vol<=0).any():
        raise ValueError("degenerate spread")
    return np.sqrt(12)*x.mean(axis=-2)/vol

def effects(x):
    s=ratios(books(x))
    return s[...,:1]-s[...,1:]

def band(x,block,n=5000):
    rng=np.random.default_rng(813000+block)
    center=effects(x)
    errors=[]
    for start in range(0,n,100):
        shape=(min(100,n-start),len(x))
        reset=rng.random(shape)<1/block
        reset[:,0]=True
        offsets=rng.integers(0,len(x),shape)
        j=np.arange(len(x))
        last=np.maximum.accumulate(reset*j,axis=1)
        idx=(np.take_along_axis(offsets,last,axis=1)+j-last)%len(x)
        errors.extend(abs(effects(x[idx])-center).max(axis=1))
    radius=np.quantile(errors,.95)
    return np.column_stack((center-radius,center+radius))

def calculate(x):
    if x.shape!=(116,5) or not np.isfinite(x).all():
        raise ValueError("unmatched months")
    names=list(NAMES.values())
    z=np.column_stack([x,books(x)])
    stats={k:dict(mean=float(m),vol=float(v),ratio=float(s)) for k,m,v,s in zip(
        names+["mix"]+["without_"+n for n in names],z.mean(0)*12,z.std(0,ddof=1)*np.sqrt(12),ratios(z))}
    intervals={str(b):band(x,b) for b in (3,12,24)}
    halves=np.stack([effects(a) for a in np.split(x,2)])
    changes=effects(x)
    stable=[name for i,name in enumerate(names) if min(halves[:,i])>0 and
            all(a[i,0]>0 for a in intervals.values())]
    return dict(status="post-selection descriptive",promotion=False,metrics=dict(months=len(x),
        mix_ratio=stats["mix"]["ratio"],changes=dict(zip(names,changes.tolist())),stable=stable),
        stats=stats,order=names,correlations=np.corrcoef(x.T).tolist(),halves=halves.tolist(),
        bands={b:a.tolist() for b,a in intervals.items()},
        mean_changes={k:stats["mix"]["mean"]-stats["without_"+k]["mean"] for k in names})

def run(packet):
    if packet["spec"]!=spec():
        raise ValueError("registration drift")
    return calculate(load())
