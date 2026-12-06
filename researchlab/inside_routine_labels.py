"""Build as-of annual insider labels and deduplicated purchase candidates."""
import json

import pandas as pd

from researchlab.inside_routine_capture import DIRECTORY, SECTIONS

RAW = DIRECTORY / "insider_raw_quarters"


def read_section(name):
    paths = sorted(RAW.glob(f"*_{name}.parquet"))
    if len(paths) != 28:
        raise ValueError(f"Incomplete {name} coverage")
    return pd.concat([pd.read_parquet(path) for path in paths], ignore_index=True)


def candidates(sub, tx, own):
    key = "ACCESSION_NUMBER"
    if sub[key].duplicated().any() or tx.duplicated([key, "NONDERIV_TRANS_SK"]).any():
        raise ValueError("Duplicated submission or transaction identifier")
    owners = own[[key, "RPTOWNERCIK"]].dropna().drop_duplicates()
    single = owners[~owners[key].duplicated(keep=False)]
    form = sub[sub["DOCUMENT_TYPE"].eq("4")].dropna(subset=["ISSUERCIK"])
    amendments = sub.loc[sub["DOCUMENT_TYPE"].eq("4/A"),
                         ["ISSUERCIK", "DATE_OF_ORIG_SUB", "FILING_DATE"]].copy()
    records = tx.loc[
        ((tx["TRANS_CODE"].eq("P") & tx["TRANS_ACQUIRED_DISP_CD"].eq("A"))
         | (tx["TRANS_CODE"].eq("S") & tx["TRANS_ACQUIRED_DISP_CD"].eq("D")))
        & tx["EQUITY_SWAP_INVOLVED"].isin(["0","f","false","False","N","n"]),
        [key, "TRANS_DATE", "TRANS_CODE", "SECURITY_TITLE", "TRANS_SHARES",
         "TRANS_PRICEPERSHARE","DIRECT_INDIRECT_OWNERSHIP"]
    ].merge(form, on=key, validate="many_to_one").merge(single, on=key, validate="many_to_one")
    records["filing"] = pd.to_datetime(records["FILING_DATE"], format="%d-%b-%Y", errors="raise")
    records["trade"] = pd.to_datetime(records["TRANS_DATE"], format="%d-%b-%Y", errors="coerce")
    records = records[records["trade"].le(records["filing"])].copy()
    records["trade_year"] = records["trade"].dt.year
    records["trade_month"] = records["trade"].dt.month
    identities = ["ISSUERCIK", "RPTOWNERCIK"]
    outcomes = []
    for year in range(2020, 2024):
        cutoff = pd.Timestamp(year=year, month=1, day=1)
        past = records.loc[records["filing"].lt(cutoff)
                           & records["trade_year"].between(year-3, year-1)]
        every_year = past.groupby(identities)["trade_year"].nunique().eq(3)
        repeated = past.groupby([*identities, "trade_month"])["trade_year"].nunique().eq(3)
        labels = every_year[every_year].to_frame("eligible")
        labels["routine"] = repeated.groupby(level=[0,1]).any().reindex(labels.index, fill_value=False)
        labeled = records.loc[records["filing"].dt.year.eq(year) & records["TRANS_CODE"].eq("P")].merge(
            labels[["routine"]].reset_index(), on=identities, validate="many_to_one"
        )
        outcomes.append(labeled)
    result = pd.concat(outcomes, ignore_index=True)
    return result, dict(single_owner_accessions=len(single),
                        purchase_rows=len(result), amendments=len(amendments))


if __name__ == "__main__":
    tagged, totals = candidates(*(read_section(k) for k in SECTIONS))
    tagged.to_parquet(DIRECTORY / "insider_raw_tagged_candidates.parquet", index=False)
    summary = tagged.groupby([tagged["filing"].dt.year, "routine"]).agg(
        rows=("ACCESSION_NUMBER","size"), filings=("ACCESSION_NUMBER","nunique"),
        issuers=("ISSUERCIK","nunique"),
    ).reset_index().to_dict("records")
    (DIRECTORY / "classification_audit.json").write_text(json.dumps(
        dict(totals=totals, by_year=summary), indent=2) + "\n", encoding="utf-8")
    print(totals, summary)
