from network_loss import np,rd,tr,publish,local,controls,panel_2021


def evaluate(x,y,k):
    x=x-x[:21].mean(0)
    base=y[:21].mean()
    beta,_,rank,_=np.linalg.lstsq(x[:21],y[:21]-base,rcond=None)
    p=base+x@beta
    def corr(a,b):
        u,v=a-a.mean(),b-b.mean()
        scale=np.linalg.norm(u)*np.linalg.norm(v)
        return u@v/scale if scale>1e-14 else np.nan
    errors=[]
    for f in (lambda a:a,lambda a:np.clip(a,0,.1)):
        z=f(y[21:])
        errors.extend([np.mean((f(p[21:])-z)**2),np.mean((f(base)-z)**2)])
    return [corr(p[:21],y[:21]),corr(p[21:],y[21:]),rank<k,*errors]


def study(data,year,check):
    days,bars,eligible,_,events=data
    assert days[-1]<'2024'
    start=min(t for t in eligible if t.startswith(str(year)))
    names=sorted(s for group in eligible[start].values() for s in group)
    t=days.index(start)
    blocks=(len(days)-t-1)//42
    assert blocks>=5
    features=np.full((5+blocks*42,len(names),2),np.nan)
    labels=np.full((blocks*42,len(names)),np.nan)
    for j,i in enumerate(range(t-5,t+blocks*42)):
        if j%10==0:
            check()
        idx=[]
        prices=[]
        for h,s in enumerate(names):
            b=bars[s]
            if any(days[i-21]<d<=days[i] and post<=days[i] for d,post,_ in events.get(s,())):
                continue
            if not all(d in b and b[d]['v']>0 for d in days[i-21:i+1]):
                continue
            idx.append(h)
            prices.append([b[d]['c'] for d in days[i-21:i+1]])
            end=days[i+1]
            if j>=5 and end in b and b[end]['v']>0 and not any(d==end for d,_,_ in events.get(s,())):
                labels[j-5,h]=max(0.,-np.log(b[end]['c']/b[days[i]]['c']))
        r=np.diff(np.log(prices),axis=1)
        m=np.corrcoef(r)
        assert np.isfinite(m).all()
        a=m>.5
        np.fill_diagonal(a,False)
        d,q=local(a)
        features[j,idx]=np.column_stack([q,d])
    rows={1:[],12:[]}
    for i in range(0,blocks*42,42):
        check()
        for h in range(len(names)):
            y=labels[i:i+42,h]
            z=features[i:i+47,h]
            if not (np.isfinite(y).all() and np.isfinite(z).all()):
                continue
            x=np.column_stack([z[5-lag:47-lag,col] for col in range(2) for lag in range(6)])
            np.testing.assert_array_equal(x[20],z[20:26][::-1].T.flatten())
            for k in rows:
                rows[k].append(evaluate(x[:,:k],y,k))
    out=dict(possible=blocks*len(names),complete=len(rows[1]),blocks=blocks)
    for k,v in rows.items():
        fit,test,bad,mse,ref,clip,cref=np.array(v).T
        out[str(k)]=dict(fit=float(np.nanmedian(fit)),test=float(np.nanmedian(test)),
                         undefined=int(sum(~np.isfinite(test+fit))),deficient=int(bad.sum()),
                         gain=float(1-mse.sum()/ref.sum()),clipped=float(1-clip.sum()/cref.sum()))
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    controls()
    check=tr.idle_check()
    check()
    out={}
    for year,load in [(2021,lambda:panel_2021.load(check)[0]),(2022,lambda:rd.rp.load(check)[0]),(2023,lambda:rd.ac.vintage.load(check)[2])]:
        out[str(year)]=study(load(),year,check)
    check()
    publish(tr.HERE/'network_forward_result.json',dict(results=out,promotion=False))
