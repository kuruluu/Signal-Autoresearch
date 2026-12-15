# Independent calculation and stronger risk comparator

Freeze after initial SPY_RANGE pass. Rebuild daily returns from raw
records by scalar loops, compute expanding regression via centered
normal equations and reconcile forecast summaries. Strengthen the
same baseline with log mean squared open-to-open total returns through
the decision open over 5, 21 and 63 sessions. Same range addition,
cutoffs and bootstrap. Report p times four across both model pairs
and two periods. Require original non-p gates and adjusted p <=.05
for all four. Already viewed, not independent confirmation. No trades.

## Decision

Independent scalar construction and centered regression matched all
original summaries to absolute tolerance 1e-9. Both scripts reproduced
exactly. Original gains were 5.120% and 6.882%. With the open-return
controls they were 3.845% and 5.299% (four-test adjusted p 0.00080
and 0.02160). Each chronological half, year omission and QLIKE change
was favorable. The first 104 training observations plus maturity delay
are excluded from scoring. The later period uses earlier history in
training. These are reused panels, and the four tests do not correct
the full historical search. Retain a candidate SPY variance predictor
for separate matched allocation research. No independent market
confirmation, return prediction, ranking or execution claim.
