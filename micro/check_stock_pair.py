"""Small independent controls for paired IC and missing-label bounds."""
import itertools
import json
import numpy as np
import stock_pair as pair

def run():
    rng=np.random.default_rng(23916)
    def panel(duplicate):
        rows={}
        for i in range(37):
            rows[i]={}
            for g in ("a","b"):
                base,x,h=rng.normal(size=(3,28))
                if duplicate:
                    h=x.copy()
                rows[i][g]=pair.cell(base,x,h,x+h)
        return pair.summarize(rows)
    planted=panel(False)
    assert planted["metrics"]["complementary"] and not planted["promotion"]
    same=panel(True)["metrics"]
    assert not same["complementary"] and same["vs_proximity"]["bounds"]==[0,0]
    base,x,h=rng.normal(size=(3,8))
    y=np.array([1,2,3,4,5,6,np.nan,np.nan])
    intervals=pair.cell(base,x,h,y)
    for v in itertools.product([0.,2.,3.5,7.],repeat=2):
        y[-2:]=v
        full=pair.cell(base,x,h,y)
        for k in ("momentum","proximity","joint","vs_momentum","vs_proximity"):
            lo,hi=intervals[k]
            assert lo-1e-10<=full[k][0]<=hi+1e-10
    assert pair.cell(base,x,-x,y)["joint"].tolist()==[0,0]
    json.dumps(planted,allow_nan=False)
    print("Independent, redundant, opposing and 16 missing-endpoint completions passed.")

if __name__=="__main__":
    run()
