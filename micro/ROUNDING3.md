# Rounding and reservation priority intervention

Post-selection sensitivity of execution3. Freeze full factorial comparisons of
whole shares versus thousandths, original versus reversed symbol reservation
priority, one versus two sessions of cash settlement, both model arms and both
universes. Keep $10,000 capital, 15 bp per side, original full-share limit
tick, 2 percentage point weight buffer, five-session forecast schedule and
all prior inputs. Use integer units internally and export shares and actual
prices. Fractional opening orders are hypothetical only. No assumptions
about availability, fee schedules or broker execution.

Verify every original arm against settlement3. Reconstruct holdings from
order ledgers and reconcile dividends, costs, turnover, fees, missed quantity,
closing drawdown and SPY attribution. Compare annualized gaps, both halves,
paired descriptive block intervals and linked SPY dollars. Require positive
gaps in all settings and halves and positive lower intervals in both
universes to describe a robust improvement. No tuning, admission or new
market observations. A sign flip is evidence of sensitivity to execution.

## Findings

Style gaps in percentage points of annualized return, original / reverse priority

| Release | Whole | Thousandths |
| --- | --- | --- |
| T+2 | +0.597 / +0.591 | -0.241 / -0.045 |
| T+1 | +1.100 / +1.060 | +0.270 / +0.320 |

Changing priority alone had little effect for whole style orders. Under
T+2 original priority the linked SPY term fell from +$223.10 to -$100.10
when fractional quantities were allowed. The T+1 term fell from +$404.17
to +$62.27. Sector gaps also changed sign across settings. The robustness
criterion failed. Rounding affects buffer decisions, subsequent holdings,
cash availability and exposure together. This sensitivity does not establish
that rounding itself forecasts returns. Keep the result out of rankings.

Reproduce with python micro/rounding3.py under guarded paused conditions
and single-thread BLAS. The settlement3 default reservation function remains
unchanged. Whole-share original priority portfolio metrics matched exactly.
Independent exposure attribution agrees within 1e-9 absolute tolerance.
Two runs matched for all 32 books and 64 CSVs. No broker orders.
