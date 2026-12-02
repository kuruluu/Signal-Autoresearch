"""Frozen P174 mechanism evaluation; no broker calls or strategy certification."""
import hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
import pandas as pd
from .p174_causal import ROOT,OUT,load_inputs,targets,simulate
from .reality_check import stationary_indices


def daily_returns(ledger,capital=10000.):
    result=ledger.equity.pct_change(fill_method=None)
    result.iloc[0]=ledger.equity.iloc[0]/capital-1
    return result


def metrics(ledger,breaches,capital=10000.):
    wealth=ledger.equity.to_numpy();years=((ledger.index[-1]-ledger.index[0]).days+1)/365.25
    peak=np.maximum.accumulate(np.r_[capital,wealth])[1:]
    return {'sessions':len(ledger),'ending_equity':float(wealth[-1]),
            'synthetic_net_cagr':float((wealth[-1]/capital)**(1/years)-1) if wealth[-1]>0 else -1.,
            'daily_max_drawdown':float(np.max(1-wealth/peak)),
            'fees_usd':float(ledger.fees.sum()),'financing_usd':float(ledger.financing.sum()),
            'traded_notional_usd':float(ledger.turnover.sum()),'trade_tickets':int(ledger.tickets.sum()),
            'max_marked_gross_leverage':float(ledger.leverage_before_liquidation.max()) if 'leverage_before_liquidation' in ledger else None,
            'maintenance_or_equity_failure':bool(breaches),'breaches':breaches}


def month_groups(panel):
    if not panel.index.is_unique or not panel.index.is_monotonic_increasing:
        raise ValueError('Invalid return chronology')
    if not np.isfinite(panel.to_numpy()).all() or (panel<=-1).any().any():
        raise ValueError('Nonpositive or invalid growth')
    grouped=list(panel.groupby(panel.index.to_period('M')))
    months=pd.PeriodIndex([m for m,g in grouped])
    if not months.equals(pd.period_range(months.min(),months.max(),freq='M')):
        raise ValueError('Missing return month')
    width=max(len(g) for m,g in grouped);array=np.zeros((len(grouped),width,panel.shape[1]))
    for i,(m,g) in enumerate(grouped):array[i,:len(g)]=g.to_numpy()
    return array,months


def resampled_paths(groups,indices):
    """Resample month blocks, preserving every within-month daily drawdown."""
    groups=np.asarray(groups,float);indices=np.asarray(indices,int)
    if groups.ndim!=3 or indices.ndim!=2 or indices.shape[1]!=len(groups):
        raise ValueError('Invalid resampling shapes')
    if not np.isfinite(groups).all() or (groups<=-1).any():raise ValueError('Invalid growth')
    if (indices<0).any() or (indices>=len(groups)).any():raise ValueError('Invalid indices')
    cumulative=np.cumprod(1+groups,axis=1)
    equity=np.ones((len(indices),groups.shape[2]));peak=equity.copy();drawdown=np.zeros_like(equity)
    for j in range(indices.shape[1]):
        daily=equity[:,None,:]*cumulative[indices[:,j]]
        running=np.maximum.accumulate(np.maximum(daily,peak[:,None,:]),axis=1)
        drawdown=np.maximum(drawdown,np.max(1-daily/running,axis=1))
        equity=daily[:,-1,:];peak=running[:,-1,:]
    return equity**(12/indices.shape[1])-1,drawdown


def inference(panel):
    groups,months=month_groups(panel)
    assert months.equals(pd.period_range('2012-03','2023-12',freq='M'))
    monthly_logs=np.log1p(groups).sum(1)
    delta=monthly_logs[:,0]-monthly_logs[:,1];bounds=[]
    for block in [3,12,24]:
        indices=stationary_indices(len(groups),10000,1/block,np.random.default_rng(174100+block))
        cagr,dd=resampled_paths(groups,indices)
        bounds.append({'block_months':block,
                       'annual_paired_loggrowth_ci95':np.quantile(delta[indices].mean(1)*12,[.025,.975]).tolist(),
                       'conditional_cagr_ci95':dict(zip(panel.columns,np.quantile(cagr,[.025,.975],axis=0).T.tolist())),
                       'conditional_daily_drawdown_p95':dict(zip(panel.columns,np.quantile(dd,.95,axis=0).tolist()))})
    return {'months':len(groups),'annual_paired_loggrowth':float(delta.mean()*12),'bootstrap':bounds,
            'uncertainty_scope':'Fixed realized rule-return month blocks retaining daily paths; targets, financing and fees are not re-estimated on synthetic market paths.'}


def freeze():
    meta=json.loads((OUT/'completion.json').read_text())
    inputs=[ROOT/f'research/data/{s}.csv' for s in ['SPY','IEF']]
    for s,p in zip(['SPY','IEF'],inputs):assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['source_metadata'][s]['sha256']
    subprocess.run([sys.executable,'-m','unittest','tests.test_p174_causal','tests.test_p174_causal_inference','-v'],cwd=ROOT,check=True)
    paths=inputs+[Path(__file__),ROOT/'researchlab/p174_causal.py',ROOT/'researchlab/reality_check.py',
                  ROOT/'tests/test_p174_causal.py',ROOT/'tests/test_p174_causal_inference.py',OUT/'registration.json',OUT/'completion.json']
    with (OUT/'analysis_freeze.json').open('x') as f:
        json.dump({'stage':'Registered timing/accounting/inference tests passed before historical performance',
                   'hashes':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}},f,indent=2)


def run():
    for p,h in json.loads((OUT/'analysis_freeze.json').read_text())['hashes'].items():
        assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
    if (OUT/'results.json').exists():raise FileExistsError('Preserve existing results')
    op,cl=load_inputs();schedule=targets(cl)
    op=op.loc['2012-03-01':'2023-12-31'];cl=cl.loc[op.index]
    assert op.index[0]==pd.Timestamp('2012-03-01') and op.index[-1]==pd.Timestamp('2023-12-29')
    expected=pd.period_range('2012-03','2023-12',freq='M')
    assert pd.PeriodIndex(op.index.to_period('M').unique()).equals(expected)
    assert all(m in schedule for m in expected)
    control={m:np.array([.6,.4]) for m in expected};scenarios={};primary=None
    for apr in [0.,.04,.08]:
        label=f'apr_{round(apr*100):02d}';ledgers={};statistics={}
        for name,rules in [('risk_parity',schedule),('benchmark',control)]:
            ledger,fills,breaches=simulate(op,cl,rules,apr=apr)
            ledger.to_csv(OUT/f'{label}_{name}_daily.csv')
            (OUT/f'{label}_{name}_fills.json').write_text(json.dumps(fills,indent=2))
            statistics[name]=metrics(ledger,breaches);ledgers[name]=ledger
        scenarios[label]=statistics
        if apr==.08:primary=ledgers
    sufficient=all(v.equity.gt(0).all() and v.index.equals(op.index) for v in primary.values())
    if sufficient:
        panel=pd.DataFrame({n:daily_returns(l) for n,l in primary.items()});evidence=inference(panel)
        core=bool(scenarios['apr_08']['risk_parity']['synthetic_net_cagr']>0 and evidence['annual_paired_loggrowth']>0
                  and all(z['annual_paired_loggrowth_ci95'][0]>0 for z in evidence['bootstrap'])
                  and not any(v['maintenance_or_equity_failure'] for v in scenarios['apr_08'].values()))
    else:evidence={'not_computed':'Nonpositive equity or incomplete primary path'};core=False
    tiers={}
    for limit in [.2,.3,.5]:
        actual=scenarios['apr_08']['risk_parity']['daily_max_drawdown']<=limit
        uncertainty=sufficient and all(z['conditional_daily_drawdown_p95']['risk_parity']<=limit for z in evidence['bootstrap'])
        tiers[str(int(limit*100))]={'actual_drawdown_fits':bool(actual),'bootstrap_p95_fits':bool(uncertainty),
                                   'eligible_for_further_execution_validation':bool(core and actual and uncertainty)}
    final={'primary_financing_apr':.08,'scenarios':scenarios,'primary_inference':evidence,'primary_economic_gate':core,
           'drawdown_tiers':tiers,'advance':any(v['eligible_for_further_execution_validation'] for v in tiers.values()),
           'validated_strategy':False,'leaderboard_admission':False,'independent_confirmation':False,
           'limits':'Adjusted units, modeled financing/fees, shared previously viewed history. No broker orders or actual-share/dividend/margin certification.'}
    with (OUT/'results.json').open('x') as f:json.dump(final,f,indent=2,allow_nan=False)
    print(json.dumps(final,indent=2))

if __name__=='__main__':freeze() if '--freeze' in sys.argv else run()
