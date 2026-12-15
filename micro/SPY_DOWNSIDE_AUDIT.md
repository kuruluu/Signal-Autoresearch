# Is downside energy distinct from a recent decline?

Freeze after the SPY_COMPLEMENTS near miss. Its controls included
21-session return but lacked five-session direction. A negative move
can mechanically raise the downside fraction. Test a nested comparison
on the unchanged mature phase-zero SPY forecasts, viewed data only.

Let B denote the strong baseline including five-day range. D denotes
the existing fraction of squared returns due to negative days. S is
the sum of five close total returns divided by their Euclidean norm,
zero when flat. F is the fraction of five daily returns below zero.
Keep an intercept. Compare B+S vs B, B+D+S vs B+S, B+D+S vs B+D,
and B+S+F+D vs B+S+F. No selection among windows or transformations.
Reproduce B+D versus B and report within-period correlation of S and D.
The last comparison asks whether loss size adds information after
direction and frequency. Apply SPY_COMPLEMENTS gates and adjustment
across these eight comparisons. Use independent QR predictions versus
centered fits, sign and scale controls, and replay. This post-selection
diagnostic cannot overturn the earlier rejection or update the model.

## Disposition and review

D and S correlated -0.953 earlier and -0.957 later. Adding D to B+S
increased log MSE by 0.166% and 0.329%. With frequency also present
it increased error by 0.185% and 0.094%. Adding S alone to B improved
error by 1.352% and 1.750%, but corrected p values were 0.352 and
0.400. Adding S after D changed error inconsistently. No gate passed.
Both annual-group parent summaries reconciled, all QR and smearing
comparisons passed and replay matched.

Across the power audit, complement screen and this conditional test,
preserve the distinction between inconclusive detection and redundancy.
A weak standalone improvement is not evidence that two encodings of
a decline deserve separate weights. Treat D and S as one research
family and require conditioning on direction before advancing new
asymmetry measures. Neither feature enters the frozen SPY model.
