"""Capture bounded hourly inputs for the registered BTC carry diagnostic."""
import calendar
import csv
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pandas as pd

DIRECTORY = Path("research/replication_first/crypto_carry_audit")
START = pd.Timestamp("2021-01-01", tz="UTC")
END = pd.Timestamp("2024-01-01", tz="UTC")
HOUR = pd.Timedelta(hours=1)


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "research-data-coverage"}), timeout=20) as r:
        return r.read()


def spot_chunk(start):
    end = min(start + pd.Timedelta(hours=264), END) - HOUR
    params = urlencode(dict(start=start.isoformat(), end=end.isoformat(), granularity=3600))
    url = "https://api.exchange.coinbase.com/products/BTC-USD/candles?" + params
    time.sleep(0.5)
    for attempt in range(5):
        try:
            payload = json.loads(fetch(url))
            break
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise
            time.sleep(2 ** (attempt + 1))
    rows = {}
    for row in payload:
        stamp = pd.Timestamp(row[0], unit="s", tz="UTC")
        if start <= stamp <= end and (stamp + HOUR).hour == 0 and row[5] > 0:
            key = (stamp + HOUR).isoformat()
            if key in rows or row[4] <= 0:
                raise ValueError("Invalid spot candle")
            rows[key] = float(row[4])
    return rows


def expiry(year, month):
    last = calendar.monthrange(year, month)[1]
    stamp = pd.Timestamp(year=year, month=month, day=last, hour=8, tz="UTC")
    return stamp - pd.Timedelta(days=(stamp.weekday() - 4) % 7)


def futures_file(task):
    month, expiry_at = task
    symbol = "BTCUSD_" + expiry_at.strftime("%y%m%d")
    month_name = month.strftime("%Y-%m")
    url = (f"https://data.binance.vision/data/futures/cm/monthly/klines/{symbol}/1h/"
           f"{symbol}-1h-{month_name}.zip")
    try:
        archive = fetch(url)
    except HTTPError as exc:
        if exc.code == 404:
            return symbol, month_name, {}
        raise
    with ZipFile(io.BytesIO(archive)) as zipped:
        if len(zipped.namelist()) != 1:
            raise ValueError("Unexpected futures archive contents")
        with zipped.open(zipped.namelist()[0]) as f:
            rows = {}
            for row in csv.reader(io.TextIOWrapper(f)):
                if row[0] == "open_time":
                    continue
                stamp = pd.Timestamp(int(row[0]), unit="ms", tz="UTC")
                if stamp.strftime("%Y-%m") != month_name or not START <= stamp < END:
                    raise ValueError("Archive observation outside bounded month")
                close = stamp + HOUR
                if close.hour == 0 and float(row[5]) > 0:
                    if int(row[6]) != int(close.timestamp() * 1000) - 1 or float(row[4]) <= 0:
                        raise ValueError("Invalid futures candle")
                    if close.isoformat() in rows:
                        raise ValueError("Duplicate futures timestamp")
                    rows[close.isoformat()] = float(row[4])
    return symbol, month_name, rows


def capture():
    expiries = {expiry(y, m): f"BTCUSD_{expiry(y, m):%y%m%d}"
                for y in range(2021, 2025) for m in (3, 6, 9, 12)}
    tasks = []
    for month in pd.date_range(START, END - HOUR, freq="MS"):
        month_end = month + pd.offsets.MonthBegin()
        tasks.extend((month, e) for e in expiries if 14 <= (e-month).total_seconds()/86400
                     and (e-month_end).total_seconds()/86400 <= 110)
    with ThreadPoolExecutor(max_workers=1) as pool:
        spot = {}
        for rows in pool.map(spot_chunk, pd.date_range(START, END-HOUR, freq="264h")):
            if spot.keys() & rows.keys():
                raise ValueError("Overlapping spot chunks")
            spot.update(rows)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {symbol: {} for _, symbol in expiries.items()}
        absent = []
        for symbol, month, rows in pool.map(futures_file, tasks):
            if futures[symbol].keys() & rows.keys():
                raise ValueError("Overlapping futures chunks")
            futures[symbol].update(rows)
            if not rows:
                absent.append([symbol, month])
    observations = []
    for date in pd.date_range(START + pd.Timedelta(days=1), END-HOUR, freq="W-MON"):
        key = date.isoformat()
        for expiry_at, symbol in sorted(expiries.items()):
            days = (expiry_at-date).total_seconds()/86400
            if key in spot and 14 <= days <= 110 and key in futures[symbol]:
                observations.append(dict(timestamp=key, symbol=symbol, days=days,
                                         future_close=futures[symbol][key]))
                break
    return dict(spot=spot, observations=observations), dict(
        spot_closes=len(spot), weekly_basis=len(observations),
        absent_files=absent, attempted_contract_months=len(tasks),
    )


if __name__ == "__main__":
    data, quality = capture()
    (DIRECTORY / "crypto_raw_panel.json").write_text(json.dumps(data), encoding="utf-8")
    (DIRECTORY / "quality_summary.json").write_text(json.dumps(quality, indent=2)+"\n", encoding="utf-8")
    print({k: v if k != "absent_files" else len(v) for k, v in quality.items()})
