"""Single bounded historical SPY request, no brokerage account methods."""
import json
from stock_source import Alpaca,digest,store,ROOT

CACHE=ROOT.parent/"spy_overnight_1.json"


def load(fetch=False):
    if fetch and not CACHE.exists():
        reply=Alpaca().request("/v2/stocks/bars",dict(symbols="SPY",timeframe="1Day",
            start="2017-01-01",end="2023-12-29",adjustment="raw",asof="-",feed="sip",limit=10000),data=True)
        if reply.get("next_page_token") or set(reply["bars"])!={"SPY"}:
            raise ValueError("unexpected response")
        rows=reply["bars"]["SPY"]
        if not all("2017-01-01"<=r["t"][:10]<="2023-12-29" for r in rows):
            raise ValueError("date")
        store(CACHE,json.dumps(rows,sort_keys=True,allow_nan=False).encode())
    raw=CACHE.read_bytes()
    return json.loads(raw),digest(raw)


if __name__=="__main__":
    rows,h=load(True)
    print(len(rows),h)
