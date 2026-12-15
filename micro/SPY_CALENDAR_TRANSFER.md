# SPY historical calendar volume transfer

Prespecify four disjoint five-year blocks starting 1999, 2004, 2009, 2014. Fit the first two years of each and freeze for the next three, matching CALENDAR_VOLUME. Warmup uses only the preceding 25 sessions. Earlier SPY history has been viewed in other studies. This is temporal and instrument transfer on existing data, not untouched confirmation.

Predict next nominal weekday log volume relative to trailing 20-session mean, no substitution for holidays. Require valid positive volume in all windows. Baseline with intercept, weekday, absolute raw close return, current vs previous twenty and five vs preceding twenty volume logs, first and last weekday indicators. Add only third Friday. Require positive slope and positive MSE reduction in all four test blocks, pooled MSE gain >=0.5%, lower pooled MAE and event MSE, one-sided centered bootstrap p <=.025. Resample 20-scored-day circular blocks separately in each test period, 5000 draws seed 933, pool loss totals. Report ex-date coincidence and gains excluding cash ex-dates as diagnostics only. Never use ex-dates to predict. Verify calendar independently, scalar feature timing and labels, synthetic controls, QR and projection, replay. No changes to previous gates.

## Disposition

Reject transfer. All timing, projection, QR, synthetic and replay checks passed. Across 2905 evaluation sessions pooled MSE rose 0.364% and MAE rose 0.117% (MSE p .837). Test blocks 2001-03 and 2006-08 worsened by 0.890% and 1.760%, then 2011-13 and 2016-18 improved by 0.614% and 1.032%. First training coefficient negative.

Of 142 third Fridays, 47 were SPY cash ex-dates. Event-only MSE rose 0.703%. Excluding ex-dates from scoring left a 7.864% gain among the remaining 95 events but overall MSE still rose 0.011%. This is a descriptive exclusion on previously viewed dates. No basis for a new filter or causal explanation. Keep the calendar signal outside execution models.
