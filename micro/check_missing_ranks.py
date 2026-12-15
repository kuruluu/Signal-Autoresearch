"""Independent enumeration of tied, partial and complete sector loss outcomes."""
from itertools import product
import numpy as np
from extreme_forecast import intervals


def midrank(row):
    return np.array([(sum(v<t for v in row)+.5*row.count(t))/len(row) for t in row])


def run():
    cases=0
    for known in ([0,0,1,2,2],[0,0,0],[1,2,3,4,5]):
        for missing in range(4):
            lo,hi,p,ok=intervals(np.array(known+[np.nan]*missing))
            np.testing.assert_allclose(p,midrank(known))
            assert ok.tolist()==[True]*len(known)+[False]*missing
            # Include predictions outside [0,1] as permitted by unconstrained OLS.
            base=np.linspace(-.2,1.3,len(lo))
            aug=base[::-1]
            def gain(y):
                return (base-y)**2-(aug-y)**2
            lower=np.minimum(gain(lo),gain(hi)).mean()
            upper=np.maximum(gain(lo),gain(hi)).mean()
            for fill in product([0,.5,1,2,3,4,5,6],repeat=missing):
                actual=midrank(known+list(fill))
                assert np.all(actual>=lo-1e-12) and np.all(actual<=hi+1e-12)
                assert lower-1e-12<=gain(actual).mean()<=upper+1e-12
                cases+=1
            if not missing:
                assert abs(upper-lower)<1e-12
    print(cases,"rank and paired loss completions verified")


if __name__=="__main__":
    run()
