
## Stock transfer freeze after ETF failure

Use pinned stock_reversal.inputs(True), December 2022 static membership,
same 37 five-session windows January through September 2023, same sector
and prior liquidity filters. Require the additional t-252 open. Exclude
structural events including ambiguous cash within formation if recorded
by the decision date. Use price-only opens for formation because cash
posting history is incomplete. Record potential ex-dividend distortion.
Use repaired total returns for labels. No survivor-only outcome deletion.
Within each sector reuse the same residual interaction and combination.
Use stock_pair.bounds for unknown label ranks, then equal-sector and
equal-date aggregation. Require lower mean >=.02, positive halves,
positive lower mean after dropping any sector, and centered upper tail
times two <=.05 with circular four-date blocks, seed 876, 5000 draws.
Verify synthetic missing-label bounds by enumerating insertions. Audit
price-only compounded momentum against endpoints. No inference beyond
this short static cohort. No trade or ranking.

Calendar correction before any stock statistics. The first decision had
251 prior intervals, so its t-252 price precedes the pinned file. The
guard stopped before processing any cells. Mark January 3 unavailable
for all stocks. Preserve the grid and full lag, starting January 10 with
36 dates. Use nine circular blocks per draw.

## Stock disposition and three-panel review

Across 36 dates and 11 sectors, 17,320 returns were observed. Retain
bounds for 11 corporate actions, three absent exits and one absent entry.
635 stock-dates were excluded by the formation event screen. The mean
residual correlation lay between -.01581 and -.01240. The combination
lost .02170 to .02413 of rank correlation against momentum. Both tests
failed. Two runs matched including synthetic insertion and endpoint
checks. This short development period cannot establish negative alpha.

Across sector ETFs, style ETFs and stocks, keep the original momentum
comparator and reject the interaction for the tested five-session target.
No inverse search. Distinguish this short-horizon test from the source
paper. Do not infer that momentum itself is deployable from this exercise.

## Late dividend audit and chronological extension

The original stock transfer used the September-ending cash file. Before
recalculation, require exact replay against its published result. Replace
only dividend entitlements using the 85 late records already documented
in STOCK_CASH_V2.md. Count affected labels including overlapping windows
only when applicable. Preserve all other inputs, censoring, formula,
thresholds and seed. Verify a 30-day reporting margin by measuring
revisions on exits at least 30 days before the original cutoff.

Score the identical interaction on the 12 October 2 onward Q4 dates
and separately the eight with 30 days reporting margin. Preserve four-date
blocks and keep results separate from January-September. These dates
have been viewed on other signals. Do not reverse or promote.

## Revision results and review

continuous_vintage.py reproduced the unmodified scores and checked every
return change against added cash divided by entry price. Of 17,320 observed
stock-dates, 82 changed, by up to 2.236 percentage points. All affected
exits fell in the last 30 days of the September file. This is empirical
coverage for one snapshot comparison only, not a guarantee of completeness.

Lower and upper incremental rank correlations after revisions were
[-.02384,-.02141]. Q4 yielded [-.00738,-.00440] and the eight earlier
windows [-.01045,-.00597]. All failed. Two executions matched. Keep
the formulation retired. For future tests on this cohort, stock_vintage.load
provides original, corrected and extended samples plus the revision map.
Use mature for sensitivity to recent exits. Report corrected and original
results separately. Never use subsequently reported cash as a predictor.
