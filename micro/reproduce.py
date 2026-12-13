"""Offline review of published aggregate results. No SQLite or network writes."""
import os
for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[k]="1"
import json
from pathlib import Path
import panel
import reference
import formula


def summary(reg):
    result=panel.score(reg)
    independent=reference.verify(reg,result)
    books=result["books"]
    edge=result["incremental_cagr"]
    # Linear interpolation is only descriptive because trades use whole shares.
    breakeven=None
    for a,b in (("0","5"),("5","15")):
        if edge[a]*edge[b]<=0 and edge[a]!=edge[b]:
            breakeven=int(a)+(int(b)-int(a))*edge[a]/(edge[a]-edge[b])
    return dict(status=result["status"],first=result["first"],last=result["last"],dates=result["dates"],
        independent=independent,primary=result["horizons"]["5"],ties=result["ties"],
        secondary_ic={k:result["horizons"][k]["ic"] for k in ("1","20")},
        annualized={name:{key:r["cagr"] for key,r in book.items()} for name,book in books.items()},
        candidate_stress=books["candidate"]["15"],spy=result["spy"],matched=result["matched"],
        break_even_vs_momentum_bp=breakeven,incremental_cagr=edge,hash=formula.digest(result))


if __name__=="__main__":
    saved=json.loads(Path("micro/sector_result.json").read_text())
    reg=saved["registration"]
    if reg["formula_hash"]!=formula.digest(reg["formula"]) or summary(reg)!=saved["results"]:
        raise ValueError("registered aggregate mismatch")
    print("Exact replay and scalar verification passed",saved["trial"])
