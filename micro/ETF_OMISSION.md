# Pre-fit ETF omission audit 01

Use the same archived sector panel and registrations as translation.py.
Reproduce the nine-name accounts first. Remove each name from raw inputs
and target columns before computing features, within-date ranks, label
demeaning and all ridge fits. Require 248 five-session decisions, 170
evaluations, unchanged purge, close inputs through decision t, next-open
orders, 2020-07-22 through 2023-12-06 fills only. No sealed observations.

Run all three additions plus the reduced control, four original policies
and 5 and 15 bp per side. Preserve $10000 separate capital, T+2, order
limits, whole shares and ledger. Zero weight in the omitted slot. Top
three and retain four use surviving order. Scale rank and buffered
weights by ranks 1..8 divided by 36 with averaged ties and unchanged
two percentage point hold band. This changes maximum target to 22.22%
and is a diagnostic only. No deployment or tier admission.

For each case report terminal USD difference from matched reduced and
reduced retain4, worst omission and positive count. Require positive
gaps in all nine omissions at both rates against both controls for
robustness. Do not select a subset. Viewed sensitivity, no inference.
