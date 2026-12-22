# ETF pair checkpoint

Registration in PAIR_TRANSLATION.md. July 2020 through December 2023,
170 reused five-session decisions. Nine sector ETFs, independent $10,000
cash books, historical T+2, whole shares, pre-open limits, 15 bp each way.
SPY passive reference 11.48%. No forward validation or tier admission.

| Forecast | Rank IC | Top three | Buffered rank | Retain through fourth |
|---|---:|---:|---:|---:|
| Reduced control | .02608 | 13.67% | 13.28% | 17.40% |
| High | .04755 | 12.27% | 14.02% | 16.07% |
| Momentum | .02314 | 11.04% | 14.35% | 13.25% |
| Equal score blend | .03775 | 10.05% | 14.08% | 10.93% |

The last three columns are annualized net compound growth. The centered
increments correlated -0.120. Weak overlap alone did not establish value.
Top/middle/bottom gross five-day returns were 35.26/32.36/18.17 bp versus
36.87/18.84/30.09 for control. Ranking separated the bottom better while
the top lagged. The rank allocation kept exposure to a strong middle.

Moving the blend from concentrated selection to buffered rank raised
zero-cost CAGR from 14.03% to 16.00% and stressed CAGR by 4.03 percentage
points. About 1.97 points survived at zero cost. The remainder includes
changes in feasible fills as costs change. Annual traded NAV fell from
22.82 to 11.68 times, mean idle cash from 10.0% to 5.7%, and stressed
drawdown from 22.11% to 15.85%. This joint intervention cannot separate
diversification from the buffer. Retaining incumbents alone disappointed.

Buffered blend minus buffered control was +0.81 points, first half -0.43,
second +1.81. Its paired 95% block interval was [-1.85,+3.32] points.
Against buffered momentum the gap was -0.26 points [-2.40,+1.81].
All three screens failed. Multiple comparisons and reuse make intervals
descriptive. Preserve retain-four control as a challenger. Future work
should test bottom avoidance against equal weight and isolate the buffer
using identical ranked targets with and without the band on fresh data.
Do not retune this pair.

The worker automatically queues test, replay and local critique for pairs
in the frozen translation archive passing forward_review. New archive
versions require a separate versioned manifest to preserve old packets.
Run test_pair_queue.py for synthetic controls and check_pair_translation.py
against local worker state to verify both sets of 36 books and 72 CSVs.
Raw ledgers remain private. Aggregate output in pair_translation_result.json.
