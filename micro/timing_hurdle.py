"""Incremental notional capacity at two previously used friction assumptions."""
from pathlib import Path
import json
from publish_result import publish
root=Path(__file__).parent
if __name__=='__main__':
    scores=json.loads((root/'timing_split_result.json').read_text())['studies']
    out={}
    for k,v in scores.items():
        full,early,late=v['bp']
        assert abs(full-early-late)<1e-8
        out[k]={str(cost):dict(early_dollars=early,extra_notional_nav=max(0,early)/cost,
                              after_extra_roundtrip_bp=early-2*cost) for cost in (5,15)}
    publish(root/'timing_hurdle_result.json',dict(nav=10000,studies=out,promotion=False))
    print(out['day_reversal'])
