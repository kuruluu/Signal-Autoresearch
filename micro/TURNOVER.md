# Direct turnover control, exploratory

Before running the new arms, freeze a ten-session forecast refresh for both
the reference and the breadth model. Keep the five-session funded simulation,
2 percentage point drift buffer, $10,000 starting capital, settlement, limit
orders and daily retries. Only change the schedule for accepting new rankings.
Recompute share targets every five sessions from the active ranking. Always
initialize at the first decision. Test both calendar offsets, holding the last
available scores on skipped updates. No future scores or choice of best offset.

Primary comparison is each slower reference versus the original reference
at 15 bp per side. Compare breadth under the same schedules. Report both
offsets, drawdown, idle cash, turnover, paired eight-decision block intervals,
and 0 and 5 bp sensitivity. A lower trading frequency is useful here only
if it reduces turnover and improves net CAGR in both offsets and both halves
without worse drawdown. Reused 2020-2023 development data, descriptive only.
No changes to eligibility, funding permissions or candidate rankings.

## Findings

The slower reference passed the descriptive 15 bp checks. Even and odd offsets
reduced turnover 44.1% and 41.2%, raised annualized return 0.25 and 0.89
percentage points, and reduced drawdown 0.75 and 0.59 points respectively.
Both halves improved, but one paired interval included zero. Cash exposure
also changed. At 5 bp the gains were -0.075 and +0.732 points, and at zero
cost -0.070 and +0.158 points. The slower breadth model missed the drawdown
and second-half criteria on the odd offset. Neither matched-schedule breadth
contrast excluded zero at 15 bp. No basis for picking a particular calendar
offset, calling breadth independently predictive, or changing the default.
Retain both slower schedules as sensitivity checks in new execution studies.

Two sequential guarded runs produced identical metrics and 36 identical CSVs.
Use python micro/turnover_control.py with single-thread BLAS while the worker
is in a guarded idle slot. Compare turnover_control_result.json. The diagnostic
uses overlapping books on the same data. Intervals are descriptive, unadjusted
for the broader search. Independent dates remain necessary.
