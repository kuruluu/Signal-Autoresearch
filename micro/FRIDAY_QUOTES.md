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

## Automatic follow-up registration

After a matching D.friday1 advisory completes, the single worker may
register one Python diagnostic per supported role. Model text is evidence
only. Preserve the original request, advisory and code hashes. Report
descriptive sensitivity only at both endpoints on previously viewed dates.
Use same paired names and minimum six unless explicitly stated.

* depth compares minimum displayed size changes on pairs where both
  spreads equal one cent. Report quantity ratios, no share conversion.
* missing bounds the full equal-name, equal-month saving when each
  invalid half-spread lies in [0,10] bp. This assumption is illustrative.
* ticks decomposes mean saving into price denominator and dollar width
  changes holding prior width fixed first.
* quarter compares the mean paired saving for March, June, September and
  December with the remaining months, without a new significance claim.

Retained snapshots lack full quote sequences and displaced holiday
sessions. Record stability and holiday audits as unavailable, do not
synthesize records. Replay calculations before requesting local critique.
No automatic promotion, external requests or change in CPU limits.

## Verification on cached evidence

check_friday_queue.py used an isolated in-memory queue with fixture
advisory text and actual pinned quotes. All six routes replayed, duplicate
registration was suppressed and altered packets rejected. The worker
will register production results only after each real advisory completes.
Synthetic queue results are separate from worker progress.

At 09:35, 28 months had at least six pairs with a one-cent spread both
days. Displayed size declined 6.45% in that subset. At 15:55 the change
was -0.46% across 56 months. The illustrative missing-quote bounds
span -0.0844 to +0.0911 bp in the morning and -0.0257 to -0.0063 bp
in the afternoon. The morning sign is sensitive to exclusions.
Morning mean savings comprise -0.0035 bp denominator and -0.0488 bp
width effects. Quarter-month morning savings averaged -0.1507 bp
versus +0.0024 otherwise. The latter split is descriptive, with no
calendar timing recommendation. No quote sequences or displaced holiday
sessions were reconstructed.
