# Directional transfer on nine style and size ETFs

Freeze before scoring. Use ETF_TRANSFER.md universe and pinned raw data, with
one extra literal SIP close on 2017-12-29 for 252-session warm-up only. Use
raw closes and volumes for features. No dividend records before 2019 are
needed to calculate the forecast target. Verify 252 trailing observations
before any feature enters training. Dates already viewed for activity research.

Use the original three registrations, with no changes to diagnostics.walk.
Compare incremental Spearman correlation of predictions with next-open through
five sessions later total returns against the common momentum, volatility and
dollar-volume control. Refit each model on the new cohort only, starting in
2019 with 78 decisions before testing, a one-decision embargo and 26-decision
refits. Check every forecast with augmented least squares. Primary comparisons
are day_reversal, intermediate12 and high. Require positive halves and one-sided
p <= .05 after three comparisons, using 5000 centered circular eight-date
bootstrap draws with seed 711. No selection of dates or sign.

Compare buffered rank portfolios at 5 and 15 bp per side using $10,000 each.
Only the original five-session refresh. No optimization. Recognize dividends on
ex-date but hold them unavailable for spending throughout the experiment because
the cache lacks confirmed payment dates. Report this conservative sensitivity
and an identically treated SPY open reference. Require positive net incremental
CAGR at both costs, positive halves at stress and no worse stress drawdown for
economic interest. Retain failures. This uses overlapping dates, holdings and
retrospectively chosen funds and cannot confer independent confirmation.

## Outcome

All three incremental rank correlations were negative in each half. Mean gains
were -0.0202 for day reversal, -0.0180 for intermediate momentum and -0.0039
for high proximity. All three descriptive intervals included zero. None passed
economic or predictive requirements. At 15 bp, annualized returns relative to
the control fell by 3.61, 0.53 and 0.13 percentage points respectively.

The control's positive raw rank correlation (0.0728) did not imply market
outperformance. Its annualized return was 10.91% versus SPY 11.48% at 15 bp,
and 11.62% versus SPY 11.88% at 5 bp. The stress control had a 24.54% drawdown.
No changes to validated rankings. Keep earlier sector findings scoped to that
universe. Do not treat transfer failures as proof of a reverse effect.

Two runs reproduced all metrics and 20 identical order and matched-lot files.
Use etf_transfer_source.py followed by direction_transfer.py --warmup for
bounded input acquisition. Run python micro/direction_transfer.py in a guarded
idle slot with single-thread BLAS and the original local registration database.
The new cohort, forecast combinations, and all 170 dates are now viewed.
SPY uses the same prior-open sizing convention as preopen.passive. Portfolio
dividend payment lag is a conservative scenario, not a historical payment record.
