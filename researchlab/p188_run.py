import csv,hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p185_dispersion import forward_target,forecasts
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p188_external_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p188_timing','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p188_run.py','researchlab/p185_dispersion.py','researchlab/reality_check.py','tests/test_p188_timing.py','research/replication_first/p188_external_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Before outcomes; tests/sourcehashes passed','hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/'research/replication_first/p180_audit/gwz_up_to2021.zip') as z:c=pd.read_csv(io.BytesIO(z.read('vp_M.csv')),index_col=0)
    x=c['202112'].dropna();x.index=pd.PeriodIndex(x.index.astype(str),freq='M');assert len(x)==384 and str(x.index[0])=='1990-01'
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:s=z.read(z.namelist()[0]).decode()
    rows=[r for r in csv.reader(io.StringIO(s)) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    m=pd.DataFrame([[float(r[1])/100,float(r[4])/100] for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M'),columns=['excess','rf']).loc[x.index]
    y=np.log1p(m.excess+m.rf)-np.log1p(m.rf);results={'effects':{},'forecast':{}}
    for name,(start,end) in reg['effect_windows'].items():
        results['effects'][name]={}
        for h in reg['horizons']:
            p=pd.DataFrame({'x':x,'y':forward_target(y,h)}).loc[start:pd.Period(end,freq='M')-h];assert p.notna().all().all()
            xx=p.x.to_numpy();yy=p.y.to_numpy();xc=xx-xx.mean();yc=yy-yy.mean();b=float(np.dot(xc,yc)/np.dot(xc,xc));bounds=[]
            for block in [12,24,60]:
                ix=stationary_indices(len(p),20000,1/block,np.random.default_rng(188000+h*1000+block+(100000 if name=='later' else 0)))
                bx=xx[ix];by=yy[ix];bx-=bx.mean(1,keepdims=True);by-=by.mean(1,keepdims=True);beta=(bx*by).sum(1)/(bx*bx).sum(1)
                bounds.append({'block_months':block,'slope_familywise_ci95':np.quantile(beta,[.025/3,1-.025/3]).tolist()});del ix,bx,by
            results['effects'][name][str(h)]={'pairs':len(p),'slope':b,'bootstrap':bounds,'gate':bool(b>0 and all(a['slope_familywise_ci95'][0]>0 for a in bounds))}
            print('Effect',name,h,'done',flush=True)
    for h in reg['horizons']:
        panel=forecasts(x,y,h,training_formation='1990-01');panel.to_csv(OUT/f'forecast_h{h}.csv')
        p=panel.loc['2014-12':pd.Period('2021-12',freq='M')-h];assert p.index.equals(pd.period_range('2014-12',pd.Period('2021-12',freq='M')-h,freq='M'))
        base=(p.actual-p['mean'])**2;model=(p.actual-p.forecast)**2;loss=(base-model).to_numpy();bounds=[]
        for block in [12,24,60]:
            ix=stationary_indices(len(p),20000,1/block,np.random.default_rng(188000+200000+h*1000+block));bounds.append({'block_months':block,'loss_improvement_familywise_ci95':np.quantile(loss[ix].mean(1),[.025/3,1-.025/3]).tolist()})
        r2=float(1-model.sum()/base.sum());results['forecast'][str(h)]={'forecasts':len(p),'R2OS':r2,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(a['loss_improvement_familywise_ci95'][0]>0 for a in bounds))}
        print('Forecast',h,'done',flush=True)
    results.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(results,f,indent=2,allow_nan=False)
    print(json.dumps(results,indent=2))


if __name__=='__main__':main()
