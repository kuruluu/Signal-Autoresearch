import csv,hashlib,io,json,subprocess,sys,tarfile,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p195_cfv import daily_section
from .p197_momentum import deciles,features,dynamic,sharpe
from .reality_check import stationary_indices

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p197_native_001'


def source_panel(path,suffix):
    with tarfile.open(path,'r:gz') as z:
        m=next(m for m in z.getmembers() if m.name.split('/')[-1]==suffix)
        return deciles(z.extractfile(m).read())


def slope(x,y):
    xx=x-x.mean(axis=-1,keepdims=True)
    den=(xx*xx).sum(axis=-1)
    if (den<=0).any():raise ValueError('Bootstrap slope unidentified; do not drop draws')
    return (xx*(y-y.mean(axis=-1,keepdims=True))).sum(axis=-1)/den


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run')
    reg=json.loads((OUT/'registration.json').read_text())
    amendment=json.loads((OUT/'registration_addendum.json').read_text())
    assert hashlib.sha256((OUT/'registration.json').read_bytes()).hexdigest()==amendment['original_registration_sha256']
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p197_momentum','-q'],cwd=ROOT,check=True)
    # Validate alignment before freezing, without estimating effect/strategy outcomes.
    with zipfile.ZipFile(ROOT/'research/replication_first/p195_audit/ff3_daily_20220331.zip') as z:
        d=daily_section(z.read(z.namelist()[0]).decode(),columns=['Mkt-RF','SMB','HML','RF'])
    market_day=d['Mkt-RF']+d.RF
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:
        rows=[r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    market_month=pd.Series([(float(r[1])+float(r[4]))/100 for r in rows],index=pd.PeriodIndex([r[0].strip() for r in rows],freq='M'))
    panels={}
    for name,archive in [('historical','DM_data_2014_02.tar.gz'),('later','DM_data_2017_03.tar.gz')]:
        path=ROOT/'research/replication_first/p197_audit'/archive
        m=source_panel(path,'m_m_pt_tot.txt');m.index=m.index.to_period('M')
        if m.index.has_duplicates:raise ValueError('Duplicate monthly date')
        dd=source_panel(path,'d_m_pt_tot.txt')
        panels[name]=features(m[10]-m[1],dd[10]-dd[1],market_month,market_day)
    paths=['researchlab/p197_momentum.py','researchlab/p197_run.py','researchlab/p195_cfv.py','researchlab/reality_check.py','tests/test_p197_momentum.py','research/replication_first/p197_native_001/registration.json','research/replication_first/p197_native_001/registration_addendum.json']+list(reg['inputs'])
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Input alignment, hashes and tests checked before empirical effects/strategies','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    result={}
    for name,f in panels.items():
        first,last=reg['windows'][name]
        effect=f.loc['1928-07':'2013-03'] if name=='historical' else f.loc[first:last]
        s=dynamic(f).loc[first:last]
        x=effect.x.to_numpy();y=effect.wml.to_numpy();b=float(slope(x,y))
        scores=sharpe(s[['static','cvol','inversevar','dynamic']].to_numpy());bounds=[]
        for block in reg['bootstrap']['blocks_months']:
            rng=np.random.default_rng(197001+block+(100000 if name=='later' else 0))
            ix=stationary_indices(len(effect),20000,1/block,rng)
            # Later short samples can lack bear observations in a draw. Abort rather than silently remove draws.
            bs=slope(x[ix],y[ix])
            ix2=stationary_indices(len(s),20000,1/block,rng)
            values=s[['cvol','dynamic']].to_numpy()[ix2]
            sr=values.mean(1)/values.std(1,ddof=1)*np.sqrt(12)
            delta=sr[:,1]-sr[:,0]
            bounds.append({'block_months':block,'effect_slope_ci97_5':np.quantile(bs,[.0125,.9875]).tolist(),'dynamic_minus_cvol_sharpe_ci97_5':np.quantile(delta,[.0125,.9875]).tolist()})
        result[name]={'effect_months':len(effect),'effect_slope':b,'strategy_months':len(s),'strategy_order':['static','cvol','inversevar','dynamic'],'annualized_sharpes':scores.tolist(),'dynamic_minus_cvol_sharpe':float(scores[3]-scores[1]),'monthly_mean_unnormalized_profit':s[['static','cvol','inversevar','dynamic']].mean().tolist(),'weight_min':s.filter(like='w_').min().to_dict(),'weight_max':s.filter(like='w_').max().to_dict(),'bootstrap':bounds,'effect_gate':bool(b<0 and all(v['effect_slope_ci97_5'][1]<0 for v in bounds)),'sharpe_gate':bool(scores[3]>scores[1] and all(v['dynamic_minus_cvol_sharpe_ci97_5'][0]>0 for v in bounds))}
        # Preserve each completed window if a subsequent input/bootstrap gate aborts.
        with (OUT/(name+'_results.json')).open('x') as h:json.dump(result[name],h,indent=2,allow_nan=False)
    result.update(validated_strategy=False,leaderboard_admission=False,orders_placed=False)
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
