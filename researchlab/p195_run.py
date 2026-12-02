import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from .p195_cfv import daily_section,native_quarterly,causal_monthly,pc_share,forecast
from .reality_check import stationary_indices
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p195_cfv_001'


def main():
    if (OUT/'analysis_freeze.json').exists():raise ValueError('Preserve frozen run; inspect before restarting')
    reg=json.loads((OUT/'registration.json').read_text())
    for n,h in reg['inputs'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p195_cfv','-q'],cwd=ROOT,check=True)
    audit=ROOT/'research/replication_first/p195_audit'
    with zipfile.ZipFile(audit/'industry10_daily_20220331.zip') as z:
        industry=daily_section(z.read(z.namelist()[0]).decode(),'Average Equal Weighted Returns -- Daily').loc[:'2021-12-31']
    with zipfile.ZipFile(audit/'ff3_daily_20220331.zip') as z:
        ff=daily_section(z.read(z.namelist()[0]).decode(),columns=['Mkt-RF','SMB','HML','RF']).loc[:'2021-12-31']
    assert industry.shape[1]==10 and industry.index.equals(ff.index)
    paths=['researchlab/p195_cfv.py','researchlab/p195_run.py','researchlab/reality_check.py','tests/test_p195_cfv.py','research/replication_first/p195_cfv_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump({'stage':'Input hashes/calendars/sentinels and synthetic timing tests checked before outcomes','daily_rows':len(ff),'hashes':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}},f,indent=2)
    industry=industry.sub(ff.RF,axis=0);market=ff['Mkt-RF']
    vol=native_quarterly(industry.loc['1964-01-01':'2018-12-31'],market.loc['1964-01-01':'2018-12-31'])
    assert vol.index.equals(pd.period_range('1964Q1','2018Q4',freq='Q'))
    vol.to_csv(OUT/'native_quarterly_vol.csv');a=vol.to_numpy();share=pc_share(a);bounds=[]
    for block in [4,12,20]:
        ix=stationary_indices(len(a),20000,1/block,np.random.default_rng(195000+block));values=[]
        for k in range(0,len(ix),256):
            draw=a[ix[k:k+256]];draw-=draw.mean(1,keepdims=True);norm=np.sqrt((draw*draw).sum(1))
            if (norm<=0).any():raise ValueError('Degenerate bootstrap volatility')
            draw/=norm[:,None,:];corr=np.einsum('bni,bnj->bij',draw,draw)
            values.extend((np.linalg.eigvalsh(corr)[:,-1]/a.shape[1]).tolist())
        bounds.append({'quarter_block':block,'PC1_share_ci95':np.quantile(values,[.025,.975]).tolist()})
        print('Commonality block',block,'done',flush=True)
    result={'commonality':{'quarters':len(a),'PC1_share':share,'bootstrap':bounds,'gate':bool(share>.5 and all(b['PC1_share_ci95'][0]>.5 for b in bounds))}}
    features=causal_monthly(industry,market);features.to_csv(OUT/'causal_logvol_features.csv')
    assert features.index.equals(pd.period_range('1928-01','2021-12',freq='M'))
    panel=forecast(features);panel.to_csv(OUT/'forecast_panel.csv');result['forecast']={}
    for name,(first,last) in reg['forecast_windows'].items():
        p=panel.loc[first:last];assert p.index.equals(pd.period_range(first,last,freq='M'))
        base=(p.actual-p.baseline)**2;expanded=(p.actual-p.expanded)**2;loss=(base-expanded).to_numpy();bounds=[]
        for block in [3,12,24]:
            ix=stationary_indices(len(p),20000,1/block,np.random.default_rng(195000+100000+block+(100000 if name=='later' else 0)))
            bounds.append({'month_block':block,'mean_logvol_loss_improvement_ci95':np.quantile(loss[ix].mean(1),[.025,.975]).tolist()})
        r2=float(1-expanded.sum()/base.sum());result['forecast'][name]={'months':len(p),'R2OS_vs_AR1_logvol':r2,'mean_loss_improvement':float(loss.mean()),'bootstrap':bounds,'gate':bool(r2>0 and all(b['mean_logvol_loss_improvement_ci95'][0]>0 for b in bounds))}
    result.update(validated_strategy=False,independent_confirmation=False,leaderboard_admission=False,limits=reg['classification'])
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
