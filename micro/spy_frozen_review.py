"""Unsigned scalar risk review manifest. No live prices, approval or enrollment."""
import hashlib
import json
import forward_calendar as cal
import spy_frozen as sf
tr=sf.tr


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False,
                                     separators=(",",":")).encode()).hexdigest()


def build(check):
    check()
    model=json.loads((tr.HERE/"spy_frozen_result.json").read_bytes())
    assert model==sf.run(check) and model["passes"]
    opens,cutoffs,_=cal.schedule("2027-02-01")
    assert tuple(cal.validate(opens))==cutoffs
    files=["SPY_FROZEN.md","spy_frozen.py","spy_range.py","spy_range_audit.py",
           "month_history.py","forward_calendar.py","spy_frozen_review.py"]
    pins={name:hashlib.sha256((tr.HERE/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
          for name in files}
    subject=dict(trial="SPY-frozen-variance-1",source="Alpaca SIP daily raw SPY and ex-date cash",
                 fit=model["unsigned_review"],historical_result_digest=digest(model),
                 opens=list(opens),cutoffs=list(cutoffs),files=pins)
    check()
    return dict(status="unsigned",subject=subject,sha256=digest(subject))


if __name__=="__main__":
    manifest=build(tr.idle_check())
    path=tr.HERE/"spy_frozen_review_result.json"
    if path.exists():
        assert json.loads(path.read_bytes())==manifest
    path.write_text(json.dumps(manifest,indent=2,allow_nan=False)+"\n")
    print(manifest["status"],manifest["sha256"])
