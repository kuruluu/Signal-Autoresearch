# SPY implied volatility slope | advance exploratory registration

Hypothesis: unusually high short-term fear relative to three-month risk predicts higher five-session returns as fear subsides. Expect negative slope coefficient for log(VXVCLS/VIXCLS). Distinct from historical realized variance premium and VIX futures trading.

Phase zero of spy_range_audit. At 20:00 ET require exact previous SPY session FRED values (current vintage, publication times unverified). Buy next open and measure sixth open plus intervening cash distributions. Expanding OLS with intercept, 104 or more labels exited strictly before decision. Compare with historical mean and controls (log VIX, log five-day range variance, trailing 21-session return). Split at 2016, exclude crossing forecasts. Training may include matured crossing labels. No data after 2023.

Require lower MSE than both comparators, median negative slope and one-sided centered circular eight-window bootstrap p <= .05 against controls in each period (5000 draws, seed 914). Screen only, no family-wide confirmation or trading. Require independent replication before deployment. Verify QR, exact lag, planted and null controls.

## Disposition

Reject for directional use. Across 300 earlier and 401 later forecasts the slope raised MSE by 2.13% and 0.41% against controls and 2.25% and 1.07% against historical means. Median coefficients were positive in both periods. No missing eligible lag pairs. No sign reversal, tuning, orders or ranking. Exact replay passed including QR and noiseless zero and planted coefficient tests. These checks do not establish statistical power.

Reproduce with the URL in spy_term.py saved as ignored micro/state/vxv_bounded_tmp.csv plus the SPY and VIX inputs in SPY_VIX.md. Run python micro/spy_term.py during a guarded worker pause.
