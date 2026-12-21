# Lagged peer links, transfer 01

Feng et al., Temporal Relational Ranking for Stock Prediction
https://arxiv.org/pdf/1809.09441 sections 4.1, 4.2, 5.1.1 and Table 1.
See rank_screen.json DOI 10.1145/3309547 for publication metadata.
The authors fit on 2013-15, validate on 2016 and evaluate in 2017.
They retain 1026 NASDAQ and 1737 NYSE stocks after whole-sample
availability and price screens. Price-level inputs depend on full-period
maxima, though these constants cancel in simple return labels. Industry
and Wikidata links need historical vintages. The daily top selection
uses same-close fills and omits costs. Neither assumption is suitable
after a close-based decision. Exact replication remains blocked by
missing original panels and dated relationships. No claims about the
original model's performance from the following proxy.

The equal-weight return of all other names is an affine transformation
of own return within each date. Its centered value is minus one eighth
of centered own return for nine names. A successful peer forecast must
therefore demonstrate information beyond own reversal.

Freeze a positive five-session transmission hypothesis on both existing
nine-ETF sector and style discovery2 panels. Same 248 dates and viewed
pre-2024 histories, including retrospective universe limitations. Require
all nine complete names per date, no imputation. At 20:00 ET on t use
63 daily close returns ending t-5. Demean each day across names. Weight
other names by positive residual correlation normalized to sum to one,
falling back to uniform when mass <= 1e-12. Subtract uniform weights
before aggregating the five-day returns ending t. No graph tuning.
Use lagged_links.py peer, SHA256 of LF-normalized bytes
fc86f678e63401e817fc0827f89c89bc6db774630ff9c5988bf08379d3456e21.

Compare with seven original controls from direction_pipeline.features
plus log mean dollar volume over 21 sessions ending t-5. Center midranks
and standardize within date. Use auto_discovery.forecast with original
purge, ridge and refit schedule. Require independent solver agreement.
Labels are total returns from next open through sixth open. Demand 170
evaluation rows per panel, positive median coefficient, mean incremental
rank IC >= .01, positive full IC and gain in both halves of each panel.
Use exact_replay.score with the conservative existing 264 multiplier,
seed 819, 20000 circular eight-row block draws and adjusted p <= .05.
Reject on any failure. This viewed-history screen cannot promote a
strategy. No orders, portfolio or zero-cost return estimates. Any
subsequent economic test requires its own execution and cost registration.
