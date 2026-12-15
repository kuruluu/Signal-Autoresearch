# Forecast tracking risk against SPY

New exploratory target on viewed sector and style ETF panels. At 20:00 ET
every fifth session from first 2019 session through last full window before
2024, predict each ETF's log mean squared daily total return difference
from SPY over t+1 to t+6 opens. Use cash at the ex-date open. No inference
about return direction or profitability.

Fit separate pooled expanding OLS for each nine-fund panel. Baseline has
fund intercepts, log mean squared daily active returns and SPY returns over
5, 21 and 63 intervals ending at t open. MSE floor 1e-12 inside each log.
First score in 2021. Use only training windows ending strictly before t.
Test each additional feature separately.
* Participation. Log mean shares over five sessions ending at t close
  divided by mean shares over the preceding 21 sessions, minus the
  panel average log ratio. Unusually high relative turnover could precede
  further repricing, expecting a positive coefficient.
* Concentration. Largest squared active return over last 21 intervals
  through t open divided by their sum (zero if all zero). A single
  transient jump might inflate the historical risk estimate, expecting
  a negative coefficient.

Use all nine funds, equal-date mean squared log forecast errors. Require
>=1% reduction, both halves positive, expected median slope sign, >=140
windows and centered one-sided circular eight-window paired bootstrap
p times four <=.05, 5000 draws seed 815. Require both panels for further
study. Keep all failures. Controls include synthetic nulls and planted
signals, independent fits, and chronology. No orders or promotion.
