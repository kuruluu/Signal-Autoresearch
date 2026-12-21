from pc_forecast import np,publish,Path


def batch(rng,n):
    z=rng.normal(size=(n,47,2))
    for t in range(1,47):
        z[:,t]=.8*z[:,t-1]+.6*z[:,t]
    noise=rng.normal(size=(n,42))
    labels=np.stack([noise,np.maximum(-noise,0),np.maximum(-noise-2*z[:,5:,0],0)],axis=2)
    windows=np.lib.stride_tricks.sliding_window_view(z,6,axis=1)[...,::-1]
    for p in (1,2):
        for lag in (0,5):
            x=windows[:,:,:p,:lag+1].reshape(n,42,-1)
            assert np.array_equal(x[:,:,0],z[:,5:,0])
            x=x-x[:,:21].mean(1,keepdims=True)
            y=labels-labels[:,:21].mean(1,keepdims=True)
            q,r=np.linalg.qr(x[:,:21],mode='reduced')
            b=np.linalg.solve(r,q.transpose(0,2,1)@y[:,:21])
            pred=x@b
            np.testing.assert_allclose(b[0],np.linalg.lstsq(x[0,:21],y[0,:21],rcond=None)[0],atol=1e-9)
            def norm(v):
                return np.sqrt((v*v).sum(1))
            def center(v):
                return v-v.mean(1,keepdims=True)
            a,c=center(pred[:,21:]),center(y[:,21:])
            with np.errstate(divide='ignore',invalid='ignore'):
                fit=norm(pred[:,:21])/norm(y[:,:21])
                test=(a*c).sum(1)/(norm(a)*norm(c))
            yield f'{p}x{lag+1}',np.stack([fit,test,(norm(pred[:,21:]-y[:,21:]))**2,norm(y[:,21:])**2],axis=2)


def run():
    rng=np.random.default_rng(907)
    data={}
    for _ in range(100):
        for k,v in batch(rng,100):
            data.setdefault(k,[]).append(v)
    out={}
    for k,v in data.items():
        a=np.concatenate(v)
        empirical=float(np.mean(a[:,0,0]**2))
        assert abs(empirical-np.prod(list(map(int,k.split('x'))))/20)<.01
        out[k]=dict(gaussian_r2=empirical)
        for i,name in enumerate(['null','planted'],1):
            fit,test,err,base=a[:,i,:].T
            out[k][name]=dict(fit=float(np.nanmedian(fit)),test=float(np.nanmedian(test)),
                undefined=int(sum(~np.isfinite(test+fit))),gain=float(1-err.sum()/base.sum()))
    return dict(results=out,promotion=False)


if __name__=='__main__':
    publish(Path(__file__).with_name('multiple_control_result.json'),run())
