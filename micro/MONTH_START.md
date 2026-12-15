# SPY early-month cash-flow hypothesis

Cycles 490 and 495 studied a different market (Treasury month-end).
New equity mechanism test, not a replication. Recurring cash inflows
might create early-month demand. No observation of flows or investor
identity. Freeze before scoring on pinned SPY 2016-2023 viewed data.

At 20:00 ET after observing the first trading session of each month,
measure the total return from session 2 open through session 7 open.
Control uses decision after session 11 and sessions 12 to 17 opens.
Both count observed sessions only, no need to know future closures.
Accrue cash ex-date strictly after entry through exit. Compare equal
months paired. Separate after-cost hurdle for early exposure at 15 bp
each side on raw prices and zero idle yield. These are label diagnostics
without a funded trading simulation.

Require mean early minus control >=20 bp, positive halves, positive
omitting each calendar year and centered upper one-sided p <=.05.
Also require positive mean early net label and its one-sided p <=.05.
Intersection requirement. Use 5000 circular three-month block draws
seed 902. Report paired raw and net means and median, calendar-day
holding mismatch, and lower fifth percentile bootstrap means. Require
all 96 months, reconcile scalar returns, test dividend boundaries,
single-session month shifts and future invariance. No optimization,
live trading or confirmation. Only proceed to portfolio if both pass.

## Result and post hoc attribution freeze

The paired gross advantage was 79.09 bp (centered p .0082), but
early net averaged 23.73 bp (p .1614, lower fifth percentile -14.80).
The intersection failed. No funded simulation or timing adjustment.

Diagnostic only. For each month average all five-session open-to-open
windows wholly inside that month starting on session seven or later.
Report early and original control minus this reference, equal months,
and annual paired means. Exclude three largest positive paired months
as an adverse sensitivity and report share of positive paired months.
No extra p values or strategy selection.

## Attribution result

Early beat midmonth in 60 of 96 months. The paired advantage remained
47.46 bp after removing the strongest three months. Relative to the
remaining rolling reference, early was +42.91 bp and midmonth -36.18.
The reference includes the original control and overlapping returns.
2020 was especially strong (+361.47 bp), 2016 negative (-98.24 bp).
First-half paired advantage was only 9.95 bp versus 148.22 later.
Calendar durations differed in 24 months. Both diagnostics replayed
exactly. Preserve a tentative calendar contrast for independent
replication only. No change to the failed standalone return gate.
