# ETF fill attribution on viewed simulations

Motivation from Frazzini, Israel and Moskowitz, Trading Costs of Asset
Pricing Anomalies, AQR working paper summary dated December 5, 2012
https://www.aqr.com/insights/research/working-paper/trading-costs-of-asset-pricing-anomalies
The paper uses institutional trade costs and considers portfolio
optimization. We lack its actual order data. This diagnostic compares
two modeled per-side rates, never estimates market impact or capacity.

Run fill_attribution.py on the two retained translation captures.
All 32 distinct $10,000 simulated books reconciled in both copies.
Match net P&L plus starting cash reconciles to ending equity. Summed
fill notional and costs reconcile to archived turnover and costs.
Repeated captures are duplicate checks, not new samples.

Amounts are differences from the same allocation without the candidate.
Low and high denote ending USD gaps at 5 and 15 bp. Direct is minus
the rate change times the average notional across both paths, relative
to control. Path is the change in pre-fee P&L less the average rate
times the change in notional, also relative to control. This symmetric
split allocates the interaction equally. It is an accounting identity.
Changed fill keys count date, symbol and side combinations with changed
filled quantities, including entries appearing on only one path.

Daily reversal with top three lost $681.18 relative to control under
stress. Direct cost accounts for $621.85, about 91%. Buffered 52-week
high gained $165.56 under stress despite a $64.44 direct penalty. Its
$230.00 path benefit could be specific to the simulated sizing history.
Buffered intermediate momentum had positive relative contributions from
both direct costs and path. Rank and buffered policies produced positive
gaps for both additions at both rates, but retaining through rank four
did not. These are dependent comparisons on the same dates.

Keep the original rejection decisions. Require future validation to
separate fixed-fill repricing from actual re-sizing. Include the
challenger control, evaluate against SPY, and preserve the execution
ledger. No new trading strategy or historical market data accessed.
