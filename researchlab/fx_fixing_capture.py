"""Reduce bounded EUR/USD archives to the preregistered quote windows."""
import csv
import hashlib
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zipfile import ZipFile
from zoneinfo import ZoneInfo

DIRECTORY = Path("research/replication_first/fx_fixing_audit")
LONDON, NEW_YORK = ZoneInfo("Europe/London"), ZoneInfo("America/New_York")
SOURCE = timezone(timedelta(hours=-5))
HOST = "https://www.histdata.com"
MONTHS = [f"{y:04}{m:02}" for y in range(2020,2024) for m in range(1,13)]


def calendar(month):
    day = datetime.strptime(month, "%Y%m")
    windows = {}
    holidays = {(12,24),(12,25),(12,26),(12,31),(1,1)}
    while day.strftime("%Y%m") == month:
        fix = day.replace(hour=16, tzinfo=LONDON)
        ny_fix = fix.astimezone(NEW_YORK)
        if day.weekday() < 5 and (day.month,day.day) not in holidays and ny_fix.hour == 11:
            start = fix + timedelta(minutes=3)
            end = ny_fix.replace(hour=16,minute=55)
            control_end = fix - timedelta(minutes=3)
            control_start = control_end - (end-start)
            stamps = [control_start,control_end,start,end]
            windows[day.strftime("%Y%m%d")] = [
                tuple(t.astimezone(SOURCE).strftime("%Y%m%d %H%M%S")+"000"
                      for t in (stamp, stamp + timedelta(seconds=30)))
                for stamp in stamps
            ]
        day += timedelta(days=1)
    return windows


def archive(month):
    if month not in MONTHS:
        raise ValueError("Unregistered source month")
    url = f"{HOST}/download-free-forex-data/?/ascii/tick-data-quotes/eurusd/{month[:4]}/{int(month[4:])}"
    with urlopen(url,timeout=15) as src:
        html=src.read().decode()
    form=html.split('id="file_down"',1)[1].split("</form>",1)[0]
    fields=dict(re.findall(r'name="([^"]+)"[^>]*?value="([^"]*)"',form))
    if fields["datemonth"] != month or fields["fxpair"] != "EURUSD" or fields["timeframe"] != "T":
        raise ValueError("Mismatched archive form")
    request=Request(HOST+"/get.php",data=urlencode(fields).encode(),headers={"Referer":url})
    with urlopen(request,timeout=30) as src:
        return src.read()


def extract(blob, month):
    targets = calendar(month)
    records = {day:[None]*4 for day in targets}
    with ZipFile(io.BytesIO(blob)) as z:
        name=f"DAT_ASCII_EURUSD_T_{month}.csv"
        with z.open(name) as f:
            prior=""
            for stamp, bid, ask, _ in csv.reader(io.TextIOWrapper(f, encoding="ascii")):
                if not stamp.startswith(month):
                    raise ValueError(f"Misdated tick: {month}")
                day=stamp[:8]
                if day not in targets:
                    continue
                if stamp < prior:
                    raise ValueError(f"Unsorted eligible ticks: {month} {day}")
                prior=stamp
                for i,(start,end) in enumerate(targets[day]):
                    if records[day][i] is None and start <= stamp < end:
                        bid_price,ask_price=float(bid),float(ask)
                        if 0<bid_price<=ask_price:
                            records[day][i]=[stamp,bid_price,ask_price]
    return records


def capture(month):
    directory=DIRECTORY/"fx_raw_monthly"
    path=directory/f"{month}.json"
    if path.exists():
        return
    blob=archive(month)
    records=extract(blob,month)
    payload=dict(source_sha256=hashlib.sha256(blob).hexdigest(), records=records)
    temporary=path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload),encoding="utf-8")
    temporary.replace(path)
    print(month,len(records),sum(all(x) for x in records.values()),flush=True)


if __name__ == "__main__":
    (DIRECTORY/"fx_raw_monthly").mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(capture,MONTHS))
