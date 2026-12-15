# Activity interaction audit and transfer

Freeze after the six model choices, before scoring transfer. Include all six
choices independent of their results. Lock the recorded operator per feature.
The only forecast target is absolute five-session total return. A statement
about price continuation or reversal does not specify this target. The quiet
burst definition requires a below-volatility daily move. A claim requiring a
large move is not a faithful account of this conditioning. Shock quintiles,
trading profit and correlation with raw returns are not the registered nested
forecast comparison. None of the six narratives by itself is validated here.

Use the exact activity2 nested regression, schedule and controls from
ACTIVITY_QUEUE.md on both panels. Check sector outputs against the worker.
For the second universe use ETF_TRANSFER.md and DIRECTION_TRANSFER.md inputs,
with dividend entitlements unavailable for trading until liquidation. Require
identical decision dates and numerical agreement between the two label builders.
Reconcile all orders and matched lots. Report net 15 bp buffered trial less
control CAGR, idle cash change and drawdown. Report raw turnover and fees.
No model tuning or extra operator search.

For a conservative diagnostic count six original inputs plus the three possible
operators per input on each of two panels (48 contrasts). Require a positive mean
squared error reduction in both halves of both panels and centered one-sided
eight-date block p times 48 <= .05 in both. Use 5000 draws, seed 711. Require
positive stress CAGR gaps, idle share within one percentage point and no worse
drawdown for economic interest on both. This cannot undo prior exploration.
No promotion or independent time confirmation. All dates previously viewed.

## Findings

All six additions worsened mean squared error in the sector cohort. Only
breadth and quiet burst improved it on the style cohort. No predictor passed
both panels. The large average trade proxy times log share-volume surprise
passed the preliminary economic comparison. Stress CAGR gaps were +0.057
and +0.597 percentage points on sector and style funds respectively. Both
drawdowns decreased and idle cash differences were small. Forecast error
worsened in both cohorts. No confirmation, statistical return claim or
admission. This comparison selected an economic survivor after reviewing six
choices. Diagnostics must retain that selection caveat.

Both replays produced identical metrics, 48 CSVs and manifests. Independently
verified 15,655 orders across 24 books, including limits, lot matching, costs
and terminal accounting. Recorded dividends were used in reconciliation,
not independently sourced. Run interaction_transfer.py twice with a guarded
paused worker and one numerical thread, then check_interaction_transfer.py.
The six execution3 tasks from interaction_followup.py request diagnostic
designs only and cannot change the measured results. Repeated registration
is idempotent. Keep all raw ledgers local.
