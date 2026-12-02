"""Frozen univariate original-author new-orders effect reconstruction."""
from pathlib import Path
import csv
import hashlib
import io
import json
import subprocess
import sys
import zipfile
import openpyxl
import numpy as np
import pandas as pd
from .p186_orders import pairs
from .reality_check import stationary_indices

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/replication_first/p186_author_001'


def main():
    if (OUT/'analysis_freeze.json').exists():
        raise ValueError('Frozen run exists; inspect terminal state before restart')
    reg = json.loads((OUT/'registration.json').read_text())
    for n, h in reg['inputs'].items():
        assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest() == h
    subprocess.run([sys.executable, '-m', 'unittest', 'tests.test_p186_orders', '-q'], cwd=ROOT, check=True)
    paths = ['researchlab/p186_orders.py', 'researchlab/p186_run.py', 'researchlab/reality_check.py',
             'tests/test_p186_orders.py', 'research/replication_first/p186_author_001/registration.json']
    with (OUT/'analysis_freeze.json').open('x') as f:
        json.dump({'stage': 'Input hashes and synthetic tests checked before predictive outcomes',
                   'hashes': {n: hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}}, f, indent=2)
    wb = openpyxl.load_workbook(ROOT/'research/replication_first/p186_audit/NOS_20220418.xlsx', read_only=True, data_only=True)
    rows = [(int(r[0]), float(r[1])) for r in wb['neworders_paper'].values
            if isinstance(r[0], (int, float)) and isinstance(r[1], (int, float))]
    x = pd.Series([v for _, v in rows], index=pd.PeriodIndex([str(d) for d, _ in rows], freq='M'))
    assert len(x) == 623 and str(x.index[0]) == '1958-02' and str(x.index[-1]) == '2009-12'
    with zipfile.ZipFile(ROOT/'research/replication_first/p185_audit/market_20220327.zip') as z:
        text = z.read(z.namelist()[0]).decode()
    rows = [r for r in csv.reader(io.StringIO(text)) if r and len(r[0].strip())==6 and r[0].strip().isdigit()]
    m = pd.DataFrame([[float(r[1])/100, float(r[4])/100] for r in rows],
                     index=pd.PeriodIndex([r[0].strip() for r in rows], freq='M'), columns=['excess', 'rf'])
    y = np.log1p(m.excess+m.rf)-np.log1p(m.rf)
    result = {}
    for h in reg['horizons']:
        p = pairs(x, y, h); p.to_csv(OUT/f'pairs_h{h}.csv')
        xx = p.x.to_numpy(); yy = p.y.to_numpy(); xc = xx-xx.mean(); yc = yy-yy.mean()
        b = float(np.dot(xc, yc)/np.dot(xc, xc)); intercept = float(yy.mean()-b*xx.mean())
        residual = yy-intercept-b*xx
        r2 = float(1-np.dot(residual, residual)/np.dot(yc, yc)); bounds = []
        for block in [12, 24, 60]:
            ix = stationary_indices(len(p), 20000, 1/block, np.random.default_rng(186000+1000*h+block))
            bx = xx[ix]; by = yy[ix]; bx -= bx.mean(1, keepdims=True); by -= by.mean(1, keepdims=True)
            beta = (bx*by).sum(1)/(bx*bx).sum(1)
            bounds.append({'block_months': block, 'slope_familywise_ci95': np.quantile(beta, [.025/3, 1-.025/3]).tolist()})
            del ix, bx, by
        result[str(h)] = {'pairs': len(p), 'formation_start': str(p.index[0]), 'formation_end': str(p.index[-1]),
            'slope': b, 'intercept': intercept, 'in_sample_R2': r2, 'published_slope': reg['reference_slopes'][str(h)],
            'bootstrap': bounds, 'gate': bool(b<0 and all(v['slope_familywise_ci95'][1]<0 for v in bounds))}
        print('Completed horizon', h, flush=True)
    result['validated_strategy'] = False
    result['limits'] = reg['classification']+'; descriptive effect only, no funded test or later confirmation'
    with (OUT/'results.json').open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
