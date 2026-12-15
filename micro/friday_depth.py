"""Secondary displayed size test using pinned local snapshots only."""
import json
import numpy as np
import friday_quotes as f


def run():
    prior=json.loads((f.tr.HERE/"friday_quotes_result.json").read_bytes())
    out={}
    pairs=f.schedule()
    for clock,r in prior.items():
        v=[]
        pins=[]
        for pair,n in zip(pairs,r["coverage"],strict=True):
            sizes=[]
            for d in pair:
                raw=(f.ROOT/f"{d}_{clock.replace(':','')}.json").read_bytes()
                pins.append(f.q.src.digest(raw))
                items=json.loads(raw)[1]
                sizes.append({k:min(rows[0]["bs"],rows[0]["as"]) for k,(state,rows)
                              in items.items() if state=="ok"})
            a,b=sizes
            keys=sorted(a.keys()&b.keys())
            assert len(keys)==n
            v.append(np.mean([np.log(b[k]/a[k]) for k in keys]) if n>=6 else np.nan)
        assert f.q.src.digest("".join(pins).encode())==r["pin"]
        v=np.array(v)
        ix=((np.random.default_rng(873).integers(57,size=(5000,19,1))+np.arange(3))%57).reshape(5000,57)
        draws=np.nanmean(v[ix],axis=1)
        assert np.isfinite(draws).all()
        p=min(1.,float(2*(1+(draws>=2*np.nanmean(v)).sum())/5001))
        groups=[np.arange(57),*np.array_split(np.arange(57),2),np.array([d.month%3!=0 for _,d in pairs])]
        g=[float(np.expm1(np.nanmean(v[t]))) for t in groups]
        out[clock]=dict(relative_change=g,adjusted_p=p,
                        passes=r["valid"]/57>=.8 and min(g)>0 and g[0]>=.10 and p<=.05)
    return out


if __name__=="__main__":
    report=run()
    path=f.tr.HERE/"friday_depth_result.json"
    if path.exists() and json.loads(path.read_bytes())!=report:
        raise ValueError("replay drift")
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(report)
