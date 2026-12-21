"""Exact conditional overlap using the stored transfer counts. Post-view diagnostic."""
from math import comb
from fractions import Fraction
from pathlib import Path
import json
from publish_result import publish

def run():
    d=json.loads(Path(__file__).with_name('exit_transfer_result.json').read_text())['results']
    chosen,rest=d['style']['counts']
    a,b=d['style_only']['counts']
    total=chosen+rest
    marked=total-a-b
    hits=chosen-a
    assert hits==d['overlap'] and 0<=marked<=d['sector']['counts'][0]
    probs={i:Fraction(comb(marked,i)*comb(total-marked,chosen-i),comb(total,chosen))
           for i in range(max(0,chosen+marked-total),min(marked,chosen)+1)}
    assert sum(probs.values())==1
    expected=Fraction(chosen*marked,total)
    assert sum(i*p for i,p in probs.items())==expected
    return dict(eligible=total,sector_flags_on_eligible=marked,style_flags=chosen,
                observed=hits,expected=float(expected),upper=float(sum(p for i,p in probs.items() if i>=hits)),
                promotion=False)

if __name__=='__main__':
    out=run()
    publish(Path(__file__).with_name('exit_overlap_result.json'),out)
    print(out)
