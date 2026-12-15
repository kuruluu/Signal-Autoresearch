"""Frozen paired-month quote forecasts, offline only."""
import json
import numpy as np
import friday_quotes as f


def fit(x,y):
    penalty=np.diag([0.]*9+[5.]*(x.shape[1]-9))
    b=np.linalg.solve(x.T@x+penalty,x.T@y)
    ref=np.linalg.lstsq(np.vstack([x,np.sqrt(penalty)]),np.r_[y,np.zeros(len(b))],rcond=None)[0]
    assert np.max(abs(b-ref))<1e-10
    return b


def read(check):
    pins=json.loads((f.tr.HERE/'friday_quotes_result.json').read_bytes())
    data=[]
    for clock in ('09:35','15:55'):
        hashes=[]
        values=[]
        for m,pair in enumerate(f.schedule()):
            if m%10==0:
                check()
            for d in pair:
                _,_,pin=f.snapshot(d,clock,None)
                raw=(f.ROOT/f"{d}_{clock.replace(':','')}.json").read_bytes()
                assert pin==f.q.src.digest(raw)
                hashes.append(pin)
                items=json.loads(raw)[1]
                row=[]
                for s in f.q.SYMBOLS:
                    state,rows=items[s]
                    row.append(float(rows[0]['ap']-rows[0]['bp']>.01000001) if state=='ok' else np.nan)
                values.append(row)
        assert f.q.src.digest(''.join(hashes).encode())==pins[clock]['pin']
        data.append(np.array(values))
    return data


def run(check):
    check()
    z=np.tile(np.eye(9),(20,1))
    a=np.column_stack([z,np.arange(len(z))%2])
    assert fit(a,a[:,-1])[-1]>.8 and abs(fit(a,z[:,0])[-1])<1e-10
    morning,late=read(check)
    train=[]
    losses=[]
    slopes=[]
    missing=events=matched=0
    for m in range(57):
        if m%8==0:
            check()
        if m>=12:
            x,y=np.vstack(train)[:,:-1],np.vstack(train)[:,-1]
            models=[fit(x[:,:k],y) for k in (9,11,12)]
            slopes.append(models[-1][-1])
        daily=[]
        for j in range(2):
            v,w=morning[2*m+j],late[2*m+j]
            ok=np.isfinite(v)
            if ok.sum()<6:
                continue
            matrix=np.column_stack([np.eye(9),np.full(9,j),(np.nansum(v)-v)/(ok.sum()-1),v])
            keep=ok & np.isfinite(w)
            if m>=12:
                missing+=int(ok.sum()-keep.sum())
            if keep.sum()<6:
                continue
            train.append(np.column_stack([matrix[keep],w[keep]]))
            if m>=12:
                matched+=int(keep.sum())
                events+=int(w[keep].sum())
                daily.append([np.mean((np.clip(matrix[keep,:len(b)]@b,0,1)-w[keep])**2) for b in models])
        if m>=12:
            losses.append(np.mean(daily,axis=0) if len(daily)==2 else [np.nan]*3)
    loss=np.array(losses)
    assert loss.shape==(45,3)
    idx=((np.random.default_rng(915).integers(45,size=(5000,15,1))+np.arange(3))%45).reshape(5000,45)
    n=int(np.isfinite(loss[:,0]).sum())
    report=dict(months=n,missing_pm=missing,matched=matched,wide_pm=events,
                slope=float(np.median(slopes)),brier=np.nanmean(loss,axis=0).tolist())
    passed=n>=36 and report['slope']>0
    for k,name in enumerate(('history','peers')):
        d=loss[:,k]-loss[:,2]
        gain=float(np.nanmean(d)/np.nanmean(loss[:,k]))
        halves=[float(np.nanmean(h)) for h in np.array_split(d,2)]
        boot=np.nanmean(d[idx],axis=1)
        assert np.isfinite(boot).all()
        p=(1+int((boot>=2*np.nanmean(d)).sum()))/5001
        report[name]=dict(gain=gain,halves=halves,p=p)
        passed=passed and gain>=.01 and min(halves)>0 and p<=.025
    check()
    return dict(report,passed=passed)


if __name__=="__main__":
    result=run(f.tr.idle_check())
    path=f.tr.HERE/"friday_persistence_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
