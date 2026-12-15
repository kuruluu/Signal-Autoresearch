# Stock return persistence by trading session

[Lou, Polk and Skouras (2019)](https://www.sciencedirect.com/science/article/abs/pii/S0304405X19300650)
motivate testing persistence within trading sessions and offsetting
effects across sessions. New mechanism transfer on reused 2022 and 2023
stocks. Raw daily opens and closes differ from intraday VWAP. No claim
of exact replication, market-on-close feasibility or trader identity.

Freeze 49 dates per year from range_downside, using its exact eligibility,
corporate action screens and corrected dividends. At 20:00 ET t form
21 prior close-to-open log price changes and 21 open-to-close changes
through t. No dividend predictor. Score = sum of overnight minus sum
of intraday. Within sector residualize its rank against ranks of 21-day
close return and volatility plus intercept. Evaluate t+1 open through
t+6 open. Five intraday log returns and five overnight log returns
including ex-date cash at the next open. Check their sum against the
cumulative reinvested open-to-open log return. Use standard unreinvested
cash total return for signed full-period outcome. Censor structural events
and missing intermediate bars for session outcomes, preserve bounds.

Test positive rank correlation with future overnight minus intraday,
positive overnight, negative intraday and two-sided signed full-period
association. Use sector-equal mean stock_pair.bounds per date. For
two-sided direction require the interval to exclude zero, using the
nearer endpoint, with both tails corrected. Use synchronized 5000
four-date circular block draws seed 889. Correct across eight annual
tests. Require conservative correlation >=.02 in magnitude, same sign
in both halves, positive signed lower after every sector omission and
30-day reporting margin, adjusted p <=.05 and consistency across years.
No inversion or funded claims. Verify synthetic offsetting paths and
tied ranks and original stock-date counts.

## Disposition and review

Both runs of session_persistence.py reproduced all four endpoints and
the earlier selection audit. Counts are stock-dates, missing total returns
and additional unresolved intermediate paths. Of 24,315 observations
in 2022, 32 had unresolved totals. In 2023 there were 24,353, 20
unresolved totals and one additional incomplete path.

The lower contrast correlation fell from .02259 (adjusted p .0864) to
.00380. Overnight lower correlation fell from .02170 (p .0752) to
.01454. Keep the two 2022 near misses without retuning. The intraday
component lacked a reproducible offset and full-return bounds were
[-.00454,.00241] and [.00006,.00472]. No endpoint passed both years.
The session split provides no basis for a funded directional test here.
Earlier dividend corrections are used for outcomes only.
