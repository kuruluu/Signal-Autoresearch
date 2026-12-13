"""GET only. No price records are persisted."""
import sys
import json
from datetime import datetime,timezone
sys.path.append(".")
from paperlab.broker import Alpaca, ApiError


def inspect():
    client=Alpaca()
    report={}
    sample={}
    for feed in ("iex","sip"):
        for endpoint in ("bars","quotes","trades"):
            args=dict(feed=feed,start="2023-09-29T14:00:00Z",end="2023-09-29T14:00:59Z",limit=10)
            if endpoint=="bars":
                args.update(timeframe="1Min",adjustment="raw")
            try:
                rows=client.request("/v2/stocks/SPY/"+endpoint,args,data=True)[endpoint] or []
                if any(not row["t"].startswith("2023-09-29T14:00:") for row in rows):
                    raise ValueError("date mismatch")
                report[feed+"_"+endpoint]=len(rows)
                if endpoint=="bars" and rows:
                    sample[feed]=rows[0]
            except ApiError as e:
                report[feed+"_"+endpoint]="HTTP "+str(e.status)
            except Exception as e:
                report[feed+"_"+endpoint]=type(e).__name__
    if len(sample)==2:
        report["fields_differ"]=[k for k in ("o","c","v") if sample["iex"][k]!=sample["sip"][k]]
    return dict(asof=datetime.now(timezone.utc).isoformat(),window="SPY 2023-09-29 14:00 UTC raw",
                rows_capped_10=report,live_sip="unverified",official_auction="unverified")


if __name__=="__main__":
    print(json.dumps(inspect()))
