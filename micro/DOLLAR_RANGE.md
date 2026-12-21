# Dollar range and nominal price

Blau and Whitby (2017), https://doi.org/10.1371/journal.pone.0188517
Local paper 2, pages 3, 7, 9 and 17. CRSP 1980-2012. The log of
monthly highest ask minus lowest bid predicts lower next-month market
adjusted returns, especially among names with high maximum daily returns.
Controls include size, beta, value, momentum and illiquidity. Exact
replication requires original quotes, historical universe, accounting
variables and CRSP benchmark. RANGE_RISK uses mean squared daily
log ranges and an absolute move label. It did not test this claim.

Before new outcomes, use 500 synthetic cross sections of 100 names
(seed 819). Independently sample log price and log proportional range.
Plant a negative relation between price and next return only. Then
plant a negative extra proportional range effect for the top third by
an independent lottery proxy. Verify that adding log price removes the
first apparent signal, and interacting price with the proxy isolates
the second. Test per-name unit changes and the exact coefficient
equivalence in levels. No rank transformation before residualization.
This stylized diagnostic makes no claim about real returns.
