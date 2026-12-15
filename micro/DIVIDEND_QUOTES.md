# Payment and quoted half-spreads

Register before acquisition. The failed 2023 activity study found lower volume. Test whether quoted half-spreads widen on the morning after the existing delayed payment decision, relative to the same clock five sessions before that morning. Use only the first matched peer in each original 2023 event, fixed before fetching. Include decisions with both snapshot dates in 2023. Literal symbols, asof minus, historical SIP, final eligible update strictly before 09:35 Eastern within a ten-second window, maximum five seconds old. Apply quote_source.select. Retain missing and invalid counts. No fallback quotes, orders or inferred fills.

Primary outcome in bp is the payer change minus peer change in quoted half-spread. Equal complete events per decision date then equal active dates. Require at least 80% complete events, 100 active dates, mean >=0.05 bp, both halves positive and centered one-sided circular bootstrap p <=.025 on 20-session blocks, 5000 draws seed 934 over all eligible decision sessions, preserving empty days. Report median and 5% symmetrically trimmed daily means and missingness. Existing price and volatility matching does not ensure comparable spread dynamics. Retrospective processing dates and one sample only. No strategy admission.

## Reproduction

Create the ignored schedule with dividend_quote_plan.py during a guarded idle slot. Use dividend_quote_source.py --fetch once with local Alpaca data access. The reader checks the exact plan digest, reuses prior snapshots and writes a local aggregate digest only on completion. Keep the acquisition serial. Run check_dividend_quotes.py for offline coverage and synthetic checks. It reports the available count even when acquisition is incomplete. After all 243 dates are pinned run dividend_quotes.py twice with a guarded idle slot and single-thread BLAS. Only aggregate results are eligible for version control.

## Disposition

All 243 scheduled dates retrieved and verified. 1107 of 1401 events had four valid quotes (79.015%), spanning 215 complete decision dates. Payer minus peer change in half-spread averaged +.4187 bp with median +.1591 and trimmed mean +.2731 bp. Half means +.0829 and +.7333 bp, p .1186. Coverage and inference failed. Inconclusive, no execution rule. This is a snapshot comparison and cannot measure actual order fills or establish a causal effect.
