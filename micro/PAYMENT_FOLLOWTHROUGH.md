# Activity after payment and subsequent relative returns

Viewed histories only. Preserve the failed immediate reversal in DIVIDEND_PAYMENT.
Freeze its original three matched peers per event in each year, using the
2022 transfer and 2023 payment cohorts. Anchor i strictly after payment and
processing. Wait five additional sessions. At 20:00 ET i+5 observe raw
close, volume and transaction counts through that day. Require valid 25-day
formation bars, no known structural action in formation (both effective
and processed), close >=5 and preceding 20-session mean dollar volume >=1M.
Never rematch using outcomes. Require room for exit within the calendar year.
Target payer minus peer total return i+6 to i+11 opens, cash ex-dates after
entry through exit. Report attrition and unresolved labels.

Fit on 2022, freeze for 2023. Baseline OLS intercept plus payer minus peer
differences in five-day raw close return, 20-day raw close volatility,
log mean prior 20 share volume and log mean prior 20 transaction count.
Separately add payer minus peer log ratio of five-day to preceding 20-day
mean shares or transaction count. Learn direction on training data only.
Hypothesis is that the intensity of participation after payment informs
subsequent relative repricing. Same-date matching absorbs common calendar
moves. Report first vs remaining peer sensitivity and a diagnostic using
peer one minus peer two with the same fitted coefficients. A transferable
generic effect cannot be called payment specific.

Require >=150 active dates, >=98% label coverage, >=0.5% equal-active-date
MSE reduction, positive both calendar halves and lower MAE vs baseline,
lower MSE than zero. Centered one-sided circular 20-session bootstrap on
daily mean loss gaps with empty sessions zero, 5000 draws seed 947 and
Bonferroni two <=.05. No threshold tuning, trades, or promotion. Compare
direct and QR fits, perturb future labels, verify cash arithmetic, run
planted and null controls and exact replay. Process dates are proxies.

## Disposition

Reject both forecasts. Two runs agreed. Training used 4042 observations
in 2022. The 4149 observed 2023 pairs span 222 active dates with 10
unresolved eligible pairs. Shares reduced baseline MSE by 0.0330% and
transaction counts by 0.0044%. Both worsened absolute error, first-half
MSE and nearest-peer MSE. Both lost to predicting zero relative return.
The repeated reduction in volume is not evidence of return predictability.

Nemotron advisory tasks D.paymentreturn1.direction and .placebo used
ex-dates rather than the required payment clock. The selection proposal
requested market cap without shares outstanding and restated a volume
effect. None supplied the requested falsification. Preserve the proposals
in local history only. Retire this family absent materially new evidence.
