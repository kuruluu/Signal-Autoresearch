"""Five predeclared sampling phases and fixed-prediction deletion tests."""
import json
import numpy as np
import spy_range_audit as audit
tr=audit.tr


def omit(d,base):
    best=np.argsort(-d,kind="stable")[:5]
    first=np.argmax(np.convolve(d,np.ones(8),mode="valid"))
    assert first==max(range(len(d)-7),key=lambda i:sum(d[i:i+8]))
    def remaining(idx):
        gain=(d.sum()-d[idx].sum())/(base.sum()-base[idx].sum())
        assert abs(gain-np.delete(d,idx).sum()/np.delete(base,idx).sum())<1e-10
        return float(gain)
    return remaining(best),remaining(np.arange(first,first+8))


def assess(rows):
    a=np.array(rows)
    u,v,q,b=a.T
    d=u-v
    five,block=omit(d,u)
    g=float(d.sum()/u.sum())
    mae=float(1-np.sqrt(v).mean()/np.sqrt(u).mean())
    return dict(n=len(d),gain=g,omit_five=five,omit_block=block,mae_gain=mae,
                improved=float(np.mean(d>0)),qlike=float(q.mean()),beta=float(np.median(b)),
                stable=bool(g>=.01 and min(five,block,mae,q.mean(),np.median(b))>0))


def run(check):
    assert max(omit(np.r_[1.,np.zeros(19)],np.ones(20)))==0
    assert min(omit(np.ones(20),np.ones(20)))==1
    ref=audit.run(check)
    assert ref==json.loads((tr.HERE/"spy_range_audit_result.json").read_bytes())
    out={}
    for phase in range(5):
        days,records=audit.build_records(phase)
        x=np.array([r[1] for r in records])
        y=np.array([r[2] for r in records])
        periods={"earlier":[],"later":[]}
        for j,(i,_,target) in enumerate(records):
            if j%100==0:
                check()
            n=j-1
            if n<104 or days[i][:4]<"2016"<=days[i+6][:4]:
                continue
            assert records[n-1][0]+6<i<=records[n][0]+6
            pred=audit.sr.sc.forecast(np.column_stack((np.ones(n),x[:n])),y[:n],np.r_[1.,x[j]])[0][:,0]
            u,v=(target-pred)**2
            estimates=[audit.estimate(a[:n],y[:n],a[j]) for a in (x[:,:-1],x)]
            assert max(abs(z[0]-p) for z,p in zip(estimates,pred))<1e-8
            delta=target-np.array([z[1] for z in estimates])
            q=np.expm1(delta)-delta
            periods["earlier" if days[i]<"2016" else "later"].append(
                [u,v,q[0]-q[1],estimates[1][2][-1]])
        report={k:assess(v) for k,v in periods.items()}
        if not phase:
            for k,row in report.items():
                for field in ("n","gain","qlike","beta"):
                    assert abs(row[field]-ref["strong"][k][field])<1e-9
        out[str(phase)]=report
    check()
    return out


if __name__=="__main__":
    result=run(tr.idle_check())
    path=tr.HERE/"spy_range_stability_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for k in ("earlier","later"):
        print(k,[(round(v[k]["gain"],4),round(v[k]["omit_five"],4),v[k]["stable"]) for v in result.values()])
