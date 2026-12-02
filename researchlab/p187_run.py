import csv,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p187_disagreement import effect_pairs
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p187_effect_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run; inspect state')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p187_disagreement','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p187_disagreement.py','researchlab/p187_run.py','researchlab/reality_check.py','tests/test_p187_disagreement.py','research/replication_first/p187_effect_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Before localpredictiveeffect outcomes; hashes/tests verified','hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/'research/replication_first/p180_audit/gwz_up_to2021.zip') as z:c=pd.read_csv(io.BytesIO(z.read('disag_M.csv')),index_col=0)
    x=c['202112'].dropna();x.index=pd.PeriodIndex(x.index.astype(str),freq='M')
    assert len(x)==481 and str(x.index[0])=='1981-12' and str(x.index[-1])=='2021-12'
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:s=z.read(z.namelist()[0]).decode()
    rows=[r for r in csv.reader(io.StringIO(s)) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    m=pd.DataFrame([[float(r[1])/100,float(r[4])/100] for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M'),columns=['excess','rf'])
    y=np.log1p(m.excess+m.rf)-np.log1p(m.rf);result={}
    for name,w in reg['windows'].items():
        result[name]={}
        for h in reg['horizons']:
            p=effect_pairs(x,y,h,w['first_formation'],w['last_target']);p.to_csv(OUT/f'{name}_h{h}.csv')
            xx=p.x.to_numpy();yy=p.y.to_numpy();xc=xx-xx.mean();yc=yy-yy.mean();b=float(np.dot(xc,yc)/np.dot(xc,xc));a=float(yy.mean()-b*xx.mean());res=yy-a-b*xx;r2=float(1-np.dot(res,res)/np.dot(yc,yc));bounds=[]
            for block in [12,24,60]:
                ix=stationary_indices(len(p),20000,1/block,np.random.default_rng(187000+h*1000+block+(100000 if name=='later' else 0)))
                bx=xx[ix];by=yy[ix];bx-=bx.mean(1,keepdims=True);by-=by.mean(1,keepdims=True);beta=(bx*by).sum(1)/(bx*bx).sum(1)
                bounds.append({'block_months':block,'slope_familywise_ci95':np.quantile(beta,[.025/5,1-.025/5]).tolist()});del ix,bx,by
            result[name][str(h)]={'pairs':len(p),'slope':b,'intercept':a,'in_sample_R2':r2,'bootstrap':bounds,'gate':bool(b<0 and all(z['slope_familywise_ci95'][1]<0 for z in bounds))}
            print(name,'horizon',h,'completed',flush=True)
    result.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
