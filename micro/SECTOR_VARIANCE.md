# Transfer of SPY range to sector variance

Different target from RANGE_ETF's cross-sectional move ranks. Freeze
before inspecting outcomes. Use all nine historical sector ETFs and
251 decisions as in range_etf. Pin SPY to month_history OHLC. At
20:00 ET forecast each fund's log mean square of five open-to-open
total returns from t+1 to t+6. Expand training back every five sessions
from first 2019 decision through available 63-session warmup. Include
only windows ending strictly before decision.

Pooled OLS with ETF intercepts, own and SPY close-to-close and open-to-open
log mean squares over 5, 21, 63 sessions and 21-session compounded close
returns. Add own five-session log mean squared log high/low, then SPY's
same feature. Compare own to baseline, joint to own, joint to baseline.
Equal ETF and date weights. Require >=1% log MSE improvement, positive
halves, positive excluding 2020 and after every scoring-fund omission,
positive QLIKE improvement using pooled training residual smearing,
one-sided centered p times three <=.05 using 5000 circular eight-date
draws seed 905. Resample dates jointly. Require positive median added
slopes. Verify alignment, scalar labels, normal equations and QR,
planted and null controls and exact replay. No allocation or independent
confirmation. Aggregate accuracy need not predict relative risk.

## Disposition

All 251 decisions and nine funds passed data and fit checks. The replay
matched exactly. Log MSE fell 1.631% with own range, a further 0.314%
with SPY and 1.940% jointly versus baseline. Adjusted p values 0.133,
1.000 and 0.292. All three showed positive halves, QLIKE gains and
positive leave-one-fund scoring gains. None passed. Do not pool the
2259 fund observations as independent or translate into allocations.
Preserve as descriptive evidence pending common-risk attribution.
