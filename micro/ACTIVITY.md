# Exploratory activity test, reused development data only

Before examining outcomes, fix the translation schedule (170 decisions), nine sector ETFs,
20:00 ET availability assumption, and next open to five sessions later total returns.
Compare three highest vs three lowest ratios of today's provider transaction count to
the preceding 20-session mean within ticker. Primary measure is absolute return.
Report signed returns, >2% absolute moves and halves as descriptive.
Check incremental value with expanding ridge (penalty 10, 26-decision refits, purge
last training decision) for absolute returns with vs without log count surprise,
controlling for trailing 20-session volatility, absolute day return and log share-volume
surprise. Use date-level circular eight-decision bootstrap intervals (5000, seed 711).
Separately correlate actual simulated control top3 15bp fill count on scheduled opens
with absolute SPY total returns starting at the following open for five sessions.
No tuning, promotion, or claim of unseen validation.

## Findings and exploratory follow-up

The primary high-minus-low absolute return was -0.041 percentage points
(95% block interval -0.209 to +0.132). The continuous count feature worsened
MSE by 0.51%. Own simulated fill count correlated -0.139 with later absolute
SPY returns. That measure depends on strategy mechanics.

After viewing the primary results, compare ETF-days at or above 1.5 times
their own prior average with all others. Busy observations (132 of 1530)
averaged 2.823% absolute movement versus 2.164% otherwise. Difference +0.658
percentage points (descriptive 95% interval +0.150 to +1.157). This pooled
comparison can reflect market-wide volatility. Adding the binary indicator
to the same controls reduced MSE by only 0.169% (interval -0.175% to +0.540%).
Threshold selected after inspection. No correction for exploration. No promotion.

Next replication should lock 1.5x and test separate unviewed eligible data,
including a broad-market volatility control and ticker effects. Assess movement
risk before considering any portfolio change. Absolute movement gives no direction.
See activity_result.json for all dates grouped into halves and interval summaries.

## Activity wave 1

Run micro/activity_wave1.py in the guarded idle slot with single-thread BLAS.
The optional --register switch adds two local design tasks per measured feature
after a deterministic replay. Task IDs are stable and a changed packet fails closed.
The tasks ask Nemotron to propose independent replication and risk sizing designs.
They cannot place orders or validate a strategy.

The six exploratory comparisons use the original 170 dates and absolute five-session
total return. Add ticker indicators and trailing 20-session SPY open-return volatility
to the earlier controls. Test one feature at a time. Size features are proxies based
on share volume and transaction counts. No individual investor identities are known.
The 150% burst reduced MSE by 0.136%, positive in both halves. Breadth reduced
MSE by 0.481% overall but worsened it in the second half. All six descriptive
95% intervals include zero. No selection or promotion. Full results in
activity_wave1_result.json. Independent data and execution tests remain outstanding.
