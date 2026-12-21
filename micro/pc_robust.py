from pc_spy import pc,np,Path,publish,mh,csv,json

def run():
    check=mh.tr.idle_check()
    check()
    days,o,div=mh.inputs()
    raw=Path('research/replication_first/p118_execution_inputs/SPY_1993_2023.csv').read_bytes()
    assert mh.sha256(raw).hexdigest()=='d4284f173a1c43960b8e7ab8109a529e5ce113e015baa454548247b6018c4174'
    c=np.array([float(r['close']) for r in csv.DictReader(raw.decode().splitlines())])
    assert days[-1]<'2024'
    cash=div.cumsum()
    total=(o[10:]+cash[10:]-cash[:-10])/o[:-10]-1
    rows=[]
    for t in range(420,len(days)-11,10):
        if t%100==20:
            check()
        if days[t]<'2016'<=days[t+11]:
            continue
        rows.append([int(days[t][:4]),total[t+1],pc.predict(c,t)[0][-1]/c[t]-1,0,total[:t-10].mean()])
    rows=np.array(rows)
    ref=json.loads(Path(__file__).with_name('pc_spy_result.json').read_text())['results']
    out={}
    for k,a in [('earlier',rows[rows[:,0]<2016]),('later',rows[rows[:,0]>=2016])]:
        errors=abs(a[:,2:]-a[:,1,None])
        assert len(a)==ref[k]['n']
        mse=(errors**2).mean(0)
        np.testing.assert_allclose(1-mse[0]/mse[1:],ref[k]['targets']['next_open']['gain'])
        trimmed=errors[np.argsort(abs(a[:,1]))[:-int(np.ceil(len(a)*.01))]]
        corrs=[float(np.corrcoef(a[a[:,0]!=yr,1:3].T)[0,1]) for yr in np.unique(a[:,0])]
        out[k]=dict(mae=errors.mean(0).tolist(),median=np.median(errors,axis=0).tolist(),
                    trimmed=trimmed.mean(0).tolist(),correlation_range=[min(corrs),max(corrs)])
    check()
    publish(Path(__file__).with_name('pc_robust_result.json'),dict(results=out,promotion=False))

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    run()
