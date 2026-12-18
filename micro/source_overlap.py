"""Read-only novelty review of predictors. Never select by target performance."""
import json
import sqlite3
import numpy as np
from source_intake import HERE,digest

def rank_id(x):
    if not np.isfinite(x).all() or np.ptp(x)==0:
        raise ValueError('invalid predictor')
    levels,ranks=np.unique(x,return_inverse=True)
    return min(digest(ranks.tolist()),digest((len(levels)-1-ranks).tolist()))

def audit(columns):
    seen={}
    output={}
    for name,x in columns.items():
        h=rank_id(x)
        if h in seen:
            raise ValueError('equivalent ranks or inversion: '+name+' / '+seen[h])
        seen[h]=name
        output[name]=h
    return output

def matches(db,terms):
    result={}
    for term in terms:
        pattern='%'+term+'%'
        ids=db.execute("""select id from tasks where id not like 'N.sources1.%'
            and (packet like ? or result like ?)""",(pattern,pattern))
        cycles=db.execute("select cycle from history where record like ?",(pattern,))
        result[term]=dict(tasks=[r[0] for r in ids],history=[r[0] for r in cycles])
    return result

if __name__=='__main__':
    import source_test as model
    x=np.array([1.,2.,2.,4.])
    assert rank_id(x)==rank_id(-np.log(x))
    a=model.inputs('rs',0,False)[1]
    b=model.inputs('har',0,False)[1]
    np.testing.assert_array_equal(a[:,0],b[:,0])
    labels=['close5','close21','close63','momentum21','open5','open21','open63','width5','vix','rs']
    columns=dict(zip(labels,a[:,2:].T))
    columns['har']=b[:,-1]
    db=sqlite3.connect((HERE/'state/lab.db').as_uri()+'?mode=ro',uri=True)
    print(json.dumps(dict(ranks=audit(columns),matches=matches(db,['Satchell','HAR-RV','Corsi','latest squared','one-day variance'])),indent=2))
