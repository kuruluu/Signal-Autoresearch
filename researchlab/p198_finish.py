import hashlib,io,json,subprocess,sys,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
from .p198_industry import clean,design,hac,holm,INDUSTRIES

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication_first/p198_replication_001'


def main():
    freeze=json.loads((OUT/'analysis_freeze.json').read_text());assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in freeze['hashes'].items())
    reg=json.loads((OUT/'registration.json').read_text())
    for p,h in reg['inputs'].items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    subprocess.run([sys.executable,'-m','unittest','tests.test_p198_industry','-q'],cwd=ROOT,check=True)
    paths=['researchlab/p198_industry.py','researchlab/p198_finish.py','tests/test_p198_industry.py','research/replication_first/p198_replication_001/registration.json']+list(reg['inputs'])
    with (OUT/'completion.json').open('x') as f:json.dump({'stage':'Completion after source-label mapping check: row7 is blank, industry labels rows8-41. Frozen original runner preserved; same specified G-I coefficients, no hypothesis or inputs changed.','hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}},f,indent=2)
    with zipfile.ZipFile(ROOT/next(iter(reg['inputs']))) as z:
        f=clean(pd.read_excel(io.BytesIO(z.read('Data/us_data_variables_used.xls')),sheet_name=0))
        rows=[]
        for name in ['Rlest']+INDUSTRIES:
            y,x=design(f,name,faithful_reit=True);b,t,r,c=hac(y,x)
            rows.append({'industry':name,'months':len(y),'coefficient':float(b[1]),'t_NW12':float(t[1]),'adjusted_r2':r,'p_normal':float(2*norm.sf(abs(t[1])))})
        y,x=design(f,'Rlest');b,t,r,c=hac(y,x)
        corrected=dict(industry='Rlest',coefficient=float(b[1]),t_NW12=float(t[1]),adjusted_r2=r,p_normal=float(2*norm.sf(abs(t[1]))))
        pp=[r['p_normal'] for r in rows];adjusted=holm(pp)
        for r,p in zip(rows,adjusted):r['holm_p_34']=float(p)
        pc=[corrected['p_normal']]+pp[1:];corrected_holm=holm(pc)
        # Now inspect the fixed author specification1 columns G-I, never select by fit.
        posted=pd.read_excel(io.BytesIO(z.read('Output/Output_2002_Posted.xls')),sheet_name=0,header=None)
        labels=posted.iloc[7:41,0].astype(str).str.upper().tolist()
        expected=['RLEST']+[n.upper() for n in INDUSTRIES]
        if labels!=expected:raise ValueError('Author output labels/mapping ambiguous')
        values=posted.iloc[7:41,6:9].to_numpy(float)
    calculated=np.array([[r['coefficient'],r['t_NW12'],r['adjusted_r2']] for r in rows]);errors=np.abs(calculated-values)
    result={'faithful_author_code':rows,'corrected_reit':corrected,'nominal_significant_counts':{'10percent':sum(p<.1 for p in pp),'5percent':sum(p<.05 for p in pp)},'holm_5percent_industries':[r['industry'] for r in rows if r['holm_p_34']<.05],'corrected_definition_counts':{'10percent':sum(p<.1 for p in pc),'5percent':sum(p<.05 for p in pc),'holm5percent':int(sum(corrected_holm<.05))},'author_output_comparison':{'columns':'G-I, rows8-41; source reconstruction, not published B-D','max_abs_error_all34_by_stat':errors.max(0).tolist(),'max_abs_error_ordinary33_by_stat':errors[1:].max(0).tolist(),'ordinary33_gate':bool((errors[1:]<=1e-5).all()),'faithful_reit_gate':bool((errors[0]<=1e-5).all())},'validated_strategy':False,'leaderboard_admission':False,'orders_placed':False}
    with (OUT/'results.json').open('x') as h:json.dump(result,h,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k!='faithful_author_code'},indent=2))


if __name__=='__main__':main()
