"""Capture the selected columns of the pinned SEC insider mirror."""
import hashlib
import io
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import pyarrow.parquet as pq

DIRECTORY = Path("research/replication_first/inside_routine_audit")
REVISION = "10990903244941e14a354db9882057f32968a2a7"
BASE = f"https://huggingface.co/datasets/syncster-data/economic-data/resolve/{REVISION}/sec/insider_transactions"
SECTIONS = {
    "submission": ["ACCESSION_NUMBER", "FILING_DATE", "PERIOD_OF_REPORT",
                   "DATE_OF_ORIG_SUB", "DOCUMENT_TYPE", "ISSUERCIK", "ISSUERTRADINGSYMBOL",
                   "AFF10B5ONE"],
    "nonderiv_trans": ["ACCESSION_NUMBER", "NONDERIV_TRANS_SK", "SECURITY_TITLE",
                      "TRANS_DATE", "TRANS_CODE", "EQUITY_SWAP_INVOLVED",
                      "TRANS_ACQUIRED_DISP_CD", "TRANS_SHARES", "TRANS_PRICEPERSHARE",
                      "DIRECT_INDIRECT_OWNERSHIP"],
    "reportingowner": ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"],
}


def download(table, quarter):
    url = f"{BASE}/{table}/{quarter}.parquet"
    for attempt in range(4):
        try:
            with urlopen(url, timeout=20) as source:
                data = source.read()
            break
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))
    source = pq.ParquetFile(io.BytesIO(data))
    fields = SECTIONS[table]
    missing = set(fields) - set(source.schema.names)
    if missing - {"AFF10B5ONE"}:
        raise ValueError(f"Missing fields in {quarter} {table}: {sorted(missing)}")
    columns = source.read(columns=[name for name in fields if name not in missing])
    return columns, hashlib.sha256(data).hexdigest()


def quarter_capture(quarter):
    results = {name: download(name, quarter) for name in SECTIONS}
    submission = results["submission"][0]
    accessions = submission["ACCESSION_NUMBER"].to_pylist()
    if len(accessions) != len(set(accessions)):
        raise ValueError(f"Duplicate submission accession: {quarter}")
    dates = [datetime.strptime(value,"%d-%b-%Y").date().isoformat()
             for value in submission["FILING_DATE"].to_pylist()]
    if not dates or min(dates) < "2017-01-01" or max(dates) > "2023-12-31":
        raise ValueError(f"Unbounded filing dates in {quarter}")
    parent_keys = set(accessions)
    for table in ("nonderiv_trans", "reportingowner"):
        if set(results[table][0]["ACCESSION_NUMBER"].to_pylist()) - parent_keys:
            raise ValueError(f"Unmatched accession in {quarter} {table}")
    raw = DIRECTORY / "insider_raw_quarters"
    for name, (section, _) in results.items():
        pq.write_table(section, raw / f"{quarter}_{name}.parquet")
    return {"quarter":quarter, "date_range":[min(dates),max(dates)],
            "rows":{name: len(values) for name,(values,_) in results.items()},
            "hashes":{name: digest for name,(_,digest) in results.items()}}


if __name__ == "__main__":
    (DIRECTORY / "insider_raw_quarters").mkdir(exist_ok=True)
    quarters = [f"{y}q{q}" for y in range(2017,2024) for q in range(1,5)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        quality = list(pool.map(quarter_capture, quarters))
    (DIRECTORY / "quality_summary.json").write_text(json.dumps(
        dict(revision=REVISION, quarters=quality), indent=2) + "\n", encoding="utf-8")
    print(dict(quarters=len(quality),
               filings=sum(x["rows"]["submission"] for x in quality)),flush=True)
