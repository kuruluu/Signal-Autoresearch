# Activity transfer 1, fixed before retrieving data

Test IWM IWF IWD IJR IJH IVV VTI VUG VTV as a separate retrospective liquid
US equity ETF cohort. Size, style and broad-index funds overlap the original
sectors in holdings and trading dates. This is a universe transfer, never an
independent time sample. No membership point-in-time claim. No substitutions.
Use unadjusted literal historical SIP daily bars and cash actions from Alpaca
only from 2018-01-01 through 2023-12-29. Check complete SPY session alignment,
positive fields, prior 20-session mean dollar volume above $1M and close at
least $5 on decision dates. Require unambiguous cash actions every quarter,
no splits or other structural events. Report coverage failures before scoring.
Historical revisions, transaction conditions and availability at 20:00 ET
cannot be verified. Use overnight-inclusive raw total returns and dividends
on ex dates. No assumption of an executable auction fill.

Freeze wave 1 controls, 2019 start, 78 training decisions, 26-decision refits,
one purged decision, ridge penalty 10. Use exactly the same 170 evaluation dates.
Primary feature is the transaction count burst at 1.5 times its prior 20-day
mean. Secondary features are the five other original wave 1 definitions.
Target absolute arithmetic total return from next open to five sessions later.
Compare omitted-feature versus full squared error on aligned ETF-days. Report
relative mean reduction, both chronological halves, paired circular eight-date
block intervals (5000, seed 711) and centered one-sided p-values adjusted for
six comparisons. A positive transfer requires both halves positive and adjusted
p <= .05. No eligibility promotion. Do not tune a threshold or sign. Report
raw and conditional magnitude separately. No sealed observations.

## Coverage finding before any scoring

The full-cache quarterly check failed. IWM, IWF and IWD have a July 3 ex-date
and no Q2 ex-date in 2018. Preserve that failure. No feature uses that quarter.
For a separately identified usable-window analysis require every quarter from
2018 Q4 through 2023 Q4 inclusive. Truncate before making returns. Retain all
nine symbols. IWF has distinct regular and special records on the same day
after the final outcome. Add distinct regular and special amounts, reject any
duplicate type. This coverage amendment precedes outcome inspection.

## Outcome and reproduction

Each of nine literal symbols had 1,509 daily bars. The usable window passed
the amended checks. Raw five-session absolute moves averaged 2.618% on 140
busy observations versus 2.104% on the remaining 1,390. Adding the burst flag
worsened MSE by 0.157% relative to the control forecast. All six additions
worsened MSE in the second half and none passed. Transaction activity is
associated with movement here but the tests do not support an incremental
forecast or a funded strategy. Keep original failures and pending independent
time confirmation. No new portfolio simulations are implied by this study.

Run python micro/etf_transfer_source.py to populate the ignored bounded
cache with authorized credentials. Existing files are reused. Run python
micro/etf_transfer.py in the guarded idle slot with one numerical thread.
Inputs are pinned to four response digests. Two runs matched exactly.
Dividend-inclusive outcomes were checked against direct event summation
and ridge predictions against augmented least squares. The full cohort
and all 170 development dates are now viewed for these comparisons.
