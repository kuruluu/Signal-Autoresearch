"""Earlier stressed-year price control sensitivity."""
import json
import numpy as np
import range_2022 as old
import range_price as rp


def run(check):
    history=[]
    rows=[]
    def observe(days,bars,i,cells,scored,high):
        train=[t for end,t in history if old.ac.vintage.mature(end,days[i])]
        assert scored==(len(train)>=12)
        if scored:
            sample=[pair for batch in train for pair in batch]
            cols,beta=rp.fit(np.vstack([x for x,_ in sample]),np.concatenate([p for _,p in sample]))
        group=[]
        results=[]
        for x,_,_,p,ok,names,y in cells:
            add=rp.design(names,bars,days,i)
            np.testing.assert_array_equal(x[:,-1],add[:,-1])
            z=np.column_stack([x[:,:8],add])
            group.append((z[ok]/np.sqrt(len(p)),p/np.sqrt(len(p))))
            if scored:
                base,aug=[old.alert.flags(names,z[:,cols[k]]@beta[k]) for k in ("base","count")]
                direct=old.alert.flags(names,z[:,-1])
                results.append([old.alert.bound(aug-w,y) for w in (base,direct)])
        if scored:
            rows.append((np.mean(results,0),high,old.ac.vintage.mature(days[i+6],days[-1])))
        history.append((days[i+6],group))
    parent=old.run(check,observe)
    assert parent==json.loads((rp.tr.HERE/"range_2022_result.json").read_bytes())
    a,high,mature=map(np.array,zip(*rows))
    assert a.shape==(32,2,2) and high.sum()==28
    z=a[:,:,0]
    ix=((np.random.default_rng(883).integers(32,size=(5000,8,1))+np.arange(4))%32).reshape(5000,32)
    p=np.minimum(1.,2*(1+(z[ix].mean(1)>=2*z.mean(0)).sum(0))/5001)
    halves=np.array([v.mean(0) for v in np.array_split(z,2)])
    check()
    return dict(order=["vs_controls","vs_direct"],bounds=a.mean(0).tolist(),halves=halves.tolist(),
                mature=z[mature].mean(0).tolist(),stress=z[high].mean(0).tolist(),
                quiet=z[~high].mean(0).tolist(),adjusted_p=p.tolist(),
                passes=((z.mean(0)>=.01)&(halves.min(0)>0)&(p<=.05)).tolist())


if __name__=="__main__":
    result=run(rp.tr.idle_check())
    path=rp.tr.HERE/"price_transfer_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==result
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(result)
