# Selloff and overnight drift, SPY mechanism transfer 1

Source cycles 533-535 and research/replication_first/equity_overnight_drift_audit.
The original futures tick study remains blocked. This is a new daily ETF
mechanism test. A full-session open to close return is not signed closing
order flow and an ETF overnight gap is not the futures 02:00-03:00 window.

Freeze before retrieval. Use literal SPY raw SIP daily opens and closes for
2017-01-01 through 2023-12-29. Reconcile dates and opens to the pinned SPY
series. Include earned dividends from that series at ex-date open. Reject any
calendar or price conflict before estimating. No sealed warm-up. Treat dates
as reused. Use 2017-2018 for historical inputs only. Apply the same complete
date set to every horizon from first 2019 session through six sessions before
the end. Selloff equals open-to-close simple return <= -1%, rally >= +1%.
No later adjustment to thresholds. Decisions at 20:00 ET after the close.

Primary mechanism contrast is mean close t to open t+1 total return after
selloff less rally. No tradable claim since entry would precede observation.
Secondary contrasts are t+1 open to close, t+1 close to t+2 open including
dividend, and t+1 open to t+6 open total return. Report cash effects separately.
Require at least 30 observations each side overall and 10 each half. Use
synchronized circular blocks of 20 trading days (overlapping labels and
clustering), 5000 draws, seed 711, centered one-sided p times four, 95%
descriptive intervals. Require mean difference positive, both chronological
halves positive and adjusted p <= .05. No trading claim from a difference of
conditional means. Economic check is selloff long-only arithmetic mean at
the later entries after 15 bp per side. No short, leverage, portfolio or
promotion. Report the same contrasts excluding 2020 as sensitivity only.

## Funded diagnostic registered after the conditional screen

The five-session contrast was selected on this sample. Retain the 1% decline
threshold, t+1 entry and t+6 exit. Start $10,000. Ignore overlapping alerts
and alerts with no available settled principal. Require two sessions for sale
proceeds. One opening buy attempt with a strict 102% prior-close limit rounded
down to cents, whole shares reserved including costs. Mark at closes, liquidate
at open, withhold cash dividends until the end. No borrowing or interest.
Use both 5 and 15 bp per side. Compare a one-time SPY purchase with identical
entry constraints and a descriptive constant exposure SPY path using realized
average strategy gross weight. The latter is a hindsight proxy only, with
no costs or rounding. Keep the second benchmark out of rankings. No claim
of independent confirmation from these selected historical dates.

## Findings and disposition

Of 1,252 decisions, 134 met the selloff rule and 128 the rally rule.
The primary gap and both shorter follow-ups failed the screen. The secondary
five-session return averaged +1.080% after selloffs and -0.322% after rallies.
The difference was +1.401 percentage points (20-session block interval
+0.578 to +2.393, four-test adjusted p = 0.0176). It remained +0.908 points
without 2020. This correction covers only the four horizons here.

At 15 bp each way, 69 round trips ended at $14,635.75 after $2,695.02
in modeled costs. Of 134 alerts, 64 were skipped and one failed to fill.
Net CAGR was 7.94% with 13.53% drawdown and 26.29% mean exposure.
Passive SPY earned 14.95% with 32.48% drawdown. The frictionless hindsight
exposure proxy earned 4.34%. At 5 bp the active CAGR rose to 10.82%.
Two runs reproduced all ten CSVs byte for byte. Replay the scripts in order
with the local guarded worker slot and pinned inputs, using overnight_source.py
for source preparation, overnight_transfer.py for contrasts and selloff_book.py
for portfolios. selloff_followup.py queues six diagnostic reviews.

Keep outside all rankings. These dates contributed to selection and the
funded diagnostic uses the same returns. Assess timing, volatility, crash
dependence and cross-asset transfer before seeking independent confirmation.
