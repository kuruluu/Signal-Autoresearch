# Filing lag evidence and timing controls

[Paper abstract](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3432446)
reports stronger subsequent returns for faster annual and quarterly
filers. Exact construction, universe and sorting rules remain unverified.
Keep 10-Q and 10-K distinct. Ownership reports cannot substitute.

[Microsoft](https://www.sec.gov/Archives/edgar/data/789019/0000950170-23-014423-index.htm)
and [Apple](https://www.sec.gov/Archives/edgar/data/320193/000032019323000064/0000320193-23-000064-index.htm)
provide original 10-Q metadata fixtures. Calendar days to filing versus
acceptance are 25/25 and 34/33. The proposed clock waits one complete
session strictly after filing, then considers the following open.
This is a conservative proxy, not verified public dissemination.
Supply complete exchange sessions. The helper cannot detect omitted
sessions. Exclude amendments, resolve historical CIK to tradable share
class and audit missing firms before estimating any association.

No local panel located by filename search. SEC quarter ZIP probe and
bounded EDGAR search returned HTTP 403. Check the
[SEC dataset](https://www.sec.gov/dera/data/financial-statement-data-sets.html)
for an accessible pre-2024 archive before reopening. No market outcomes
viewed or signals promoted. Run python micro/filing_clock.py for fixtures.
