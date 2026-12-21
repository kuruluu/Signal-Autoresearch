from screen_length import np,tr,publish
import json


def run():
    rng=np.random.default_rng(113)
    ref=json.loads((tr.HERE/'screen_length_result.json').read_text())['results']
    out={}
    for n in (2,8,16):
        c=ref[str(n)]['critical']
        hits=np.zeros(4,int)
        for _ in range(20):
            x=rng.normal(size=(1000,n,6))
            a=x.copy()
            for i in range(1,n):
                a[:,i]=.5*a[:,i-1]+np.sqrt(.75)*x[:,i]
            for j,z in enumerate([x,a,1.5*x,rng.standard_t(3,x.shape)/np.sqrt(3)]):
                pos=(z.reshape(1000,2,n//2,6).mean(2)>0).all(1)
                test=(z.sum(1)/np.sqrt(n)>c)&pos
                assert np.array_equal(test,(z.mean(1)>c/np.sqrt(n))&pos)
                hits[j]+=test.any(1).sum()
        out[str(n)]=dict(zip(['iid','ar_half','scale_150','heavy'],(hits/20000).tolist()))
    return dict(results=out,promotion=False)


if __name__=='__main__':
    publish(tr.HERE/'cutoff_stress_result.json',run())
