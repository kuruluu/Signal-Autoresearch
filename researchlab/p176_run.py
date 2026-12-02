"""Frozen input loading and registered stationary-block inference for P176."""
import hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
import pandas as pd
import openpyxl
from .p176_mechanism import evaluate
from .reality_check import stationary_indices

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p176_mechanism_001'

def factor(path,sheet,col):
    w=openpyxl.load_workbook(path,read_only=True,data_only=True)
    s=w[sheet];data={}
    for row in s.iter_rows(min_row=20,values_only=True):
        if not isinstance(row[0],str) or not isinstance(row[col-1],(int,float)):continue
        try:t=pd.to_datetime(row[0],format='%m/%d/%Y').to_period('M')
        except ValueError:continue
        if t in data:raise ValueError('Duplicate factor month')
        data[t]=row[col-1]
    w.close()
    return pd.Series(data)

def load():
    reg=json.loads((OUT/'registration.json').read_text())
    for p,h in reg['inputs'].items():
        if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h:raise ValueError('Input hash mismatch')
    audit=ROOT/'research/replication_first/p176_audit'
    aqr=ROOT/'research/replication_first/p171_audit/aqr_20220307.xlsx'
    data={f:factor(aqr,s,25) for f,s in [('MKT','MKT'),('SMB','SMB'),('HMLFF','HML FF'),('UMD','UMD'),('QMJ','QMJ Factors')]}
    data['RF']=factor(aqr,'RF',2)
    data['BAB']=factor(audit/'BAB_20220419.xlsx','BAB Factors',25)
    p=pd.read_csv(audit/'BRK-A_bounded.csv',index_col='date',parse_dates=True).adj_close
    monthly=p.groupby(p.index.to_period('M')).last()
    data['BRK']=monthly.pct_change(fill_method=None)
    panel=pd.DataFrame(data).loc['1980-04':'2022-01']
    assert panel.index.equals(pd.period_range('1980-04','2022-01',freq='M'))
    assert panel.notna().all().all() and np.isfinite(panel.to_numpy()).all()
    return panel

def main():
    if (OUT/'results.json').exists():raise ValueError('Preserve existing results')
    subprocess.run([sys.executable,'-m','unittest','tests.test_p176_mechanism','-q'],cwd=ROOT,check=True)
    panel=load() # date/schema validation before freeze and performance
    paths=['researchlab/p176_mechanism.py','researchlab/p176_run.py','researchlab/reality_check.py','tests/test_p176_mechanism.py','research/replication_first/p176_mechanism_001/registration.json']
    freeze={'stage':'Synthetic tests and source/calendar checks passed before performance','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}
    with (OUT/'analysis_freeze.json').open('x') as f:json.dump(freeze,f,indent=2)
    scored=evaluate(panel);assert str(scored.index[0])=='1985-04'
    scored.to_csv(OUT/'scored_panel.csv')
    result={}
    for label,start,end in [('development','1985-04','2017-12'),('later','2019-01','2022-01')]:
        s=scored.loc[start:end];v=s[['excess','incremental']].to_numpy();means=12*v.mean(0);bounds=[]
        for block in [3,12,24]:
            idx=stationary_indices(len(v),10000,1/block,np.random.default_rng(176100+block))
            ci=np.quantile(12*v[idx].mean(1),[.025,.975],axis=0)
            bounds.append({'block_months':block,'annual_gross_excess_ci95':ci[:,0].tolist(),'annual_incremental_ci95':ci[:,1].tolist()})
        result[label]={'months':len(s),'annual_arithmetic_gross_excess':float(means[0]),'annual_arithmetic_incremental':float(means[1]),'bootstrap':bounds,'gate':bool((means>0).all() and all(b['annual_gross_excess_ci95'][0]>0 and b['annual_incremental_ci95'][0]>0 for b in bounds)), 'maximum_absolute_factor_coefficient':float(s.filter(like='w_').abs().max().max())}
    result.update(validated_strategy=False,leaderboard_admission=False,independent_confirmation=False,limits='Mixed historical factor vintages; fourcomponentQMJ; factor coefficients are not gross holdings leverage; no fees/borrow/funding. Later37months only. No net capital CAGR or risk-tier certification.')
    with (OUT/'results.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
