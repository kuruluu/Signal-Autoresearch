"""Read explicitly bounded EUR/USD quote archives from the provider."""
from datetime import date, datetime, time, timedelta, timezone
import csv
import io
from urllib.parse import urlencode, urljoin
from urllib.request import build_opener, HTTPCookieProcessor, Request
import zipfile
from zoneinfo import ZoneInfo

from lxml import html

VENDOR_CLOCK = timezone(timedelta(hours=-5))
LONDON = ZoneInfo("Europe/London")
NEW_YORK = ZoneInfo("America/New_York")
MAX_ARCHIVE_BYTES = 40_000_000


def archive(year, month):
    if not 1999 <= year <= 2023 or not 1 <= month <= 12:
        raise ValueError("Requested archive outside the research window")
    url = ("https://www.histdata.com/download-free-forex-historical-data/"
           f"?/ascii/tick-data-quotes/eurusd/{year}/{month}")
    opener = build_opener(HTTPCookieProcessor())
    with opener.open(url, timeout=20) as response:
        form = html.fromstring(response.read()).get_element_by_id("file_down")
    fields = {node.get("name"):node.get("value") for node in form.xpath(".//input[@name]")}
    expected = {"datemonth":f"{year}{month:02}", "fxpair":"EURUSD", "timeframe":"T"}
    if any(fields.get(key) != value for key, value in expected.items()):
        raise ValueError("Provider form does not match requested quote archive")
    endpoint = urljoin(url, form.get("action"))
    if endpoint != "https://www.histdata.com/get.php":
        raise ValueError("Unexpected provider download endpoint")
    request = Request(endpoint, data=urlencode(fields).encode(),
                      headers={"Referer":url,"User-Agent":"Mozilla/5.0"})
    with opener.open(request, timeout=35) as response:
        raw = response.read(MAX_ARCHIVE_BYTES+1)
    if len(raw) > MAX_ARCHIVE_BYTES:
        raise ValueError("Quote archive exceeds expected size")
    return raw


def ticks(raw, year, month, *, weekdays_only=False):
    filename = f"DAT_ASCII_EURUSD_T_{year}{month:02}.csv"
    with zipfile.ZipFile(io.BytesIO(raw)) as contents, contents.open(filename) as binary:
        prefix, prior, current_day = f"{year}{month:02}", "", ""
        weekend = False
        for row in csv.reader(io.TextIOWrapper(binary)):
            if len(row) != 4:
                raise ValueError("Unexpected HistData tick schema")
            stamp = row[0]
            if not stamp.startswith(prefix) or len(stamp) != 18:
                raise ValueError("Unexpected HistData tick date or format")
            if stamp[:8] != current_day:
                current_day = stamp[:8]
                weekend = datetime.strptime(current_day,"%Y%m%d").weekday() >= 5
            if weekdays_only and weekend:
                continue
            if stamp < prior:
                raise ValueError("HistData ticks are not in time order")
            prior = stamp
            yield row


def vendor_key(day, local_time, zone):
    stamp = datetime.combine(date.fromisoformat(day), time.fromisoformat(local_time), zone)
    return stamp.astimezone(VENDOR_CLOCK).strftime("%Y%m%d %H%M%S")+"000"
