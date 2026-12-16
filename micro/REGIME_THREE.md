# Three bounded market-state tests v1

Registration before scoring. New Codex hypotheses motivated by the
market regime and common exposure concerns in N.discovery1.002 and
N.discovery1.003. Preserve all 11 declined menus. No retired pair is
reopened. No autonomous refill. One hypothesis per cycle on the viewed
fixed nine sector and nine style ETFs from DIRECTION_PIPELINE.md.
All models include its seven main controls and 63-session SPY beta
(covariance / variance of open total returns). Test a single signed
conditional loading on an existing centered standardized peer rank.
An inactive state contributes zero. SPY inputs through decision open,
ETF raw price and share inputs through close, assumed available 20:00 ET.
Use daily open total returns with cash on ex-date for SPY state.

1. Trend continuation. Positive 21-session ETF return rank when SPY's
   compounded 21-session return is positive. Broad gains may sustain trends.
2. Liquidity preference. Positive log dollar liquidity rank when SPY's
   five-session RMS exceeds its 63-session RMS. Stress may favor deep funds.
3. Defensive rotation. Negative 21-session ETF volatility rank when SPY
   is at least 5% below the highest wealth level over the current and
   preceding 63 opens. Drawdowns may increase demand for lower volatility.

Use 248 decisions every fifth session from first 2019 session to 2023.
Target centered next-open to sixth-open total returns. Rank ridge with
penalty 25, 78 initial decisions, exclude prior immature decision,
26-decision refits. Measure incremental Spearman IC over 170 dates.
Require >=30 active and >=30 inactive test dates, mean gain >=.01,
positive full and incremental means both halves, positive median added
coefficient, one-sided centered circular eight-date bootstrap p times six
<=.05, 5000 draws seed 820. Count numerical ties within 1e-12.
Both panels must pass. Fixed cohort, prior reuse and cross-panel overlap
limit inference. No trades, portfolio or confirmation. Check planted and
null, chronology, independent fits and cash labels. Review after three.
