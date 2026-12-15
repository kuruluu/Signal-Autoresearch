# SPY variance targeting, matched implementation screen

Freeze after SPY_RANGE_AUDIT. Use its strong forecasts, smeared daily
variance. Target min(1, 0.15 / sqrt(252 * forecast)) with and without
range. Compare passive SPY bought once. Reset each book to $10,000 in
each period. All capital long or idle cash, no borrowing or yield.
Use original decisions every five sessions at 20:00 ET. Size whole
shares from decision close NAV including outstanding claims. Cap buys
by available settled cash at floor-to-cent 102% decision close plus
cost. Buy only if open <= limit. Sell at open. T+3 session sale lag
as a uniform conservative proxy. Accrue dividends on ex-date before
orders and never redeploy them because payment dates are unavailable.

Test 0, 5 and 15 bp per side all-in and 15 bp delayed one session with
unchanged order quantities and limit. Liquidate at last decision +6
opens (+7 delayed). Restrict to decisions supporting both exits within
period. Daily close NAV with final liquidation at open, annualize on
252 sessions. Include fees on all fills. Verify FIFO and cash, repeat
exactly. Ledger histories remain local. Historic daily opens, limit
availability, T+3 and closing marks are approximations. No live orders.

Risk contribution requires at least one percentage point lower annual
realized volatility versus matched baseline, no worse maximum drawdown
and at most one point net CAGR sacrifice in both 15 bp scenarios in
both periods. SPY is descriptive. Report candidly if market exposure
differs. No ranking from this exploratory test.

## Decision and three-study review

Reject this allocation. Forecast quality, stronger comparator audit and
matched implementation answer different questions. The log variance
and QLIKE improvements did not imply lower realized portfolio volatility
under a capped inverse volatility rule. At 15 bp next open, 1995-2015
volatility rounded to 12.75% for both. Range earned 6.87% CAGR versus
6.79% baseline but missed the volatility gate. In 2016-2023, volatility
rose from 12.21% to 12.38%, drawdown from 21.03% to 21.52%, and CAGR
fell from 10.07% to 10.00%. Mean exposure rose from 84.09% to 84.79%
and total costs from $377 to $466. The no-cost comparison still showed
higher later volatility (12.22% versus 12.39%). Both delayed tests also
failed. No evidence that lowering costs alone would rescue the rule.

Both runs reconciled all FIFO cash flows and reproduced all 49 local
files byte for byte (24 histories plus manifest). Passive SPY uses the
same non-reinvested cash claims and opening limit. Do not interpret it
as a fully reinvested total-return index. No promotion. Next diagnose
how often the exposure cap and whole shares erase forecast differences
before considering any change to the mapping.
