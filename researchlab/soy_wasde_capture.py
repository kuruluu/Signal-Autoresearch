"""Capture dated USDA WASDE soybean balance-sheet vintages."""
import csv
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

DIRECTORY = Path("research/replication_first/soy_wasde_audit")
BASE = "https://usda.azureedge.us/sites/default/files/documents/"
ARCHIVE = "oce-wasde-report-data-2016-01-to-2020-12.zip"


def fetch(name):
    with urlopen(BASE + name, timeout=20) as source:
        return source.read()


def parse(content, first, last):
    fields = {}
    release_dates = set()
    for row in csv.DictReader(io.StringIO(content.decode("utf-8-sig"))):
        date = row["ReleaseDate"]
        if "/" in date:
            date = datetime.strptime(date, "%m/%d/%Y").date().isoformat()
        clock = row["ReleaseTime"].strip()
        if not first <= date[:7] <= last or not clock.startswith("12:00"):
            raise ValueError(f"Unexpected release stamp: {date} {clock}")
        release_dates.add(date)
        if (
            row["ReportTitle"] != "U.S. Soybeans and Products Supply and Use (Domestic Measure)"
            or row["Region"] != "United States" or row["Commodity"] != "Oilseed, Soybean"
            or row["Unit"] != "Million Bushels"
            or row["Attribute"] not in {"Ending Stocks", "Use, Total"}
        ):
            continue
        item = fields.setdefault(date, {}).setdefault(row["MarketYear"], {})
        key = row["Attribute"]
        value = float(row["Value"].replace(",", ""))
        if key in item or value <= 0:
            raise ValueError(f"Invalid soybean field at {date}, {row['MarketYear']}: {key}")
        item[key] = value
    if set(fields) != release_dates or not all(
        set(values) == {"Ending Stocks", "Use, Total"}
        for years in fields.values() for values in years.values()
    ):
        raise ValueError("Incomplete soybean balance-sheet coverage")
    return fields


def month_file(month):
    name = f"oce-wasde-report-data-{month}.csv"
    blob = fetch(name)
    return parse(blob, month, month), name, hashlib.sha256(blob).hexdigest()


if __name__ == "__main__":
    blob = fetch(ARCHIVE)
    with ZipFile(io.BytesIO(blob)) as archive:
        members = archive.namelist()
        if len(members) != 1:
            raise ValueError("Unexpected ZIP member count")
        panel = parse(archive.read(members[0]), "2016-01", "2020-12")
    months = [f"{year}-{month:02d}" for year in range(2021, 2024) for month in range(1, 13)]
    hashes = {ARCHIVE: hashlib.sha256(blob).hexdigest()}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for rows, name, digest in pool.map(month_file, months):
            if rows.keys() & panel.keys():
                raise ValueError("Overlapping release dates")
            panel.update(rows)
            hashes[name] = digest
    dates = sorted(panel)
    expected = {f"{year}-{month:02d}" for year in range(2016, 2024) for month in range(1, 13)}
    missing = sorted(expected - {date[:7] for date in dates})
    (DIRECTORY / "soybean_raw_vintages.json").write_text(json.dumps(panel, sort_keys=True), encoding="utf-8")
    (DIRECTORY / "quality_summary.json").write_text(json.dumps(dict(
        release_count=len(dates), range=[dates[0], dates[-1]], missing_months=missing,
        release_clock_et="12:00:00", source_sha256=hashes,
    ), indent=2) + "\n", encoding="utf-8")
    print(dict(releases=len(dates), missing=missing))
