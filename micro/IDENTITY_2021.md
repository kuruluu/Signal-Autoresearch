# 2021 identity audit

Use pinned coverage cache. Verify OHLCV and compare raw literal bars
with as-of histories for all names after snapshot, allowing for dated
ticker changes with matching identifier. Identify contiguous terminal
gaps and merger proximity within three calendar days of first missing
session. Include pre-year exits. Count ambiguous identifiers on issuer
side of actions, not acquiring firms. Metadata and counts only.
Unmatched histories require review. No return scoring.

Audit results. Literal daily records matched the as-of cache after
the snapshot with two mapped renames. Nine terminal gaps met merger
tolerance. CXO ended Jan 15 before the Jan 19 next session (four
calendar days). The 107 invalid records all failed volume alone.
LB accounts for 106 from Aug 3 2021, consistent with the
[separation](https://www.globenewswire.com/news-release/2021/08/03/2273578/0/en/Bath-Body-Works-Inc-Completes-Separation-of-Victoria-s-Secret.html).
BIIB accounts for Nov 6 2020, a documented
[halt](https://www.ca1.uscourts.gov/sites/ca1/files/opnfiles/22-1773P-01A.pdf#page=12).
Treat unusable records as missing. Seven names had multiple issuer
identifiers and 96 lacked identifier evidence from these actions.
Do not infer continuous identity from agreement of two vendor queries.
