# Third Friday quote test

Freeze following the sector volume difference. On the same 57 paired
Fridays 2019-2023 measure sector SIP quoted half-spread in bp immediately
before 09:35 and 15:55 Eastern. Prior-week Friday minus third Friday,
equal fund mean per month. This is a descriptive timing test. Higher
daily volume does not guarantee executable depth, fill or lower impact.
The sessions are seven days apart, so no substitution strategy is implied.

Reuse quote_source final-update criteria (ten-second lookback, five-second
freshness, positive prices and sizes, reject locked and crossed markets).
Keep individual failures and conditions locally. Require at least six
paired ETFs at each endpoint, no imputation. Report coverage and adverse
missingness. Require 80% of months, both chronological halves positive,
positive excluding quarter months and mean saving >=0.10 bp. Centered
one-sided circular three-month blocks, seed 873, 5000 draws, p times
two <=.05. Keep calendar positions in draws. Both endpoints frozen.
Aggregate output only. No orders or ranking.

## Displayed-size diagnostic

Registered during acquisition before viewing spread or depth results.
Reuse the same validity, paired coverage, samples and block method.
Measure log ratio third versus prior Friday of the smaller of reported
bid and ask sizes, averaged across eligible ETFs then months. No share
conversion or assumption about round lots beyond comparable within-name
units seven days apart. Require geometric increase >=10%, positive halves
and nonquarter months, coverage >=80%, and adjusted p <=.05 times two
within this secondary family. Descriptive only. It cannot rescue spreads.

## Results and review

friday_quotes.py --fetch populated 228 ignored local snapshots. Offline
replay matched. check_friday_quotes.py reconstructed paired half-spreads
independently and passed synthetic invalid/stale/locked and tie tests.
friday_depth.py reproduced its size results exactly. Savings arrays and
relative changes are overall, first half, second half and nonquarter.

At 09:35, 56/57 months qualified. Eight prior and one third Friday
name-snapshots were locked or crossed. Differential exclusion could
bias estimates. At 15:55 all months qualified with one third-Friday
name excluded. Half-spreads widened by 0.0523 and 0.0075 bp respectively.
Minimum displayed size changed -4.44% and -0.44%. All four directional
tests failed (adjusted p 1). No claim of significant deterioration.
The daily activity effect does not support lower execution cost at these
instants. Keep cost assumptions unchanged. Neither auctions nor realized
fill quality were measured. Six advisory diagnostics queued separately.
