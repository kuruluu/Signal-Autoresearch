"""Map the dated SPY cohort to issuer IDs using only prior filings."""
import json
import re
import unicodedata
from collections import Counter, defaultdict

import pandas as pd

from researchlab.inside_routine_capture import DIRECTORY

SUFFIXES = {"inc", "incorporated", "corporation", "corp", "company", "co",
            "limited", "ltd", "plc", "llc", "trust", "the", "reit", "and"}


def name_key(name):
    cleaned = str(name).replace("\u00c2\u00a0", " ").replace("\ufffd", " ")
    cleaned = re.sub(r"/[A-Z]{2}/?\s*$", "", cleaned, flags=re.IGNORECASE)
    name = unicodedata.normalize("NFKD", cleaned).casefold()
    name = re.sub(r"\bclass\s+[a-z0-9]+\b", "", name)
    return " ".join(token for token in re.findall(r"[a-z0-9]+", name) if token not in SUFFIXES)


def map_holdings(holdings, filings):
    candidates = defaultdict(set)
    for name, cik in filings[["ISSUERNAME", "ISSUERCIK"]].drop_duplicates().itertuples(index=False):
        if pd.notna(name) and pd.notna(cik):
            candidates[name_key(name)].add(str(cik).lstrip("0"))
    mapped = []
    for row in holdings:
        keys = sorted(candidates[name_key(row["name"])])
        mapped.append(dict(line=row["line"], name=row["name"], cik_candidates=keys))
    return mapped


if __name__ == "__main__":
    # Capture kept trading fields only. Read this one extra identity
    # column from the same bounded, pinned partitions when available.
    from researchlab.inside_routine_capture import BASE
    import io
    from concurrent.futures import ThreadPoolExecutor
    from urllib.request import urlopen
    import pyarrow.parquet as pq

    def issuer_names(quarter):
        url = f"{BASE}/submission/{quarter}.parquet"
        with urlopen(url, timeout=20) as src:
            columns = pq.read_table(io.BytesIO(src.read()),
                                    columns=["ISSUERNAME", "ISSUERCIK", "FILING_DATE"]).to_pandas()
        dates = pd.to_datetime(columns["FILING_DATE"], format="%d-%b-%Y")
        if not dates.between("2017-01-01","2019-12-31").all():
            raise ValueError("Name data beyond identity-assignment window")
        return columns[["ISSUERNAME", "ISSUERCIK"]].drop_duplicates()

    quarters = [f"{y}q{q}" for y in range(2017,2020) for q in range(1,5)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        names = pd.concat(list(pool.map(issuer_names, quarters)), ignore_index=True)
    holdings = json.loads((DIRECTORY/"spy_2018_raw_schedule.json").read_text())
    mapping = map_holdings(holdings, names)
    coverage = Counter("unique" if len(item["cik_candidates"])==1 else
                       "unmatched" if not item["cik_candidates"] else "ambiguous"
                       for item in mapping)
    cif = Counter(row["cik_candidates"][0] for row in mapping if len(row["cik_candidates"])==1)
    summary = {"holdings":len(holdings), "coverage":dict(coverage),
               "multiple_schedule_rows_same_cik":sum(n>1 for n in cif.values()),
               "unique_match_value_fraction": sum(raw["value"] for raw, mapped in
                   zip(holdings, mapping) if len(mapped["cik_candidates"]) == 1)
                   / sum(raw["value"] for raw in holdings)}
    (DIRECTORY/"insider_raw_identifier_map.json").write_text(json.dumps(mapping, indent=2)+"\n", encoding="utf-8")
    (DIRECTORY/"identifier_quality.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(summary)
