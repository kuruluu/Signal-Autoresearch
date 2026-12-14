# ETF allocation findings

On 170 five-session predictions from July 22, 2020 through December 6, 2023, replacing the top-three cutoff helped two of three candidate models. All three share exactly the same ablated forecasts. These are separate $10,000 simulations on reused data. No combined strategy or orders.

## Attribution

All numbers after IC are annualized percentage-point differences versus the same model refitted without the candidate. The five contributions add to the stressed difference up to rounding. The exact-open controls are deliberately unrealistic and isolate timing assumptions.

| Addition | Matched IC change | Ideal top three | Sizing and rounding | T+2 | Pre-open limits | 15 bp cost effect | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Daily reversal | +0.01314 | +0.64 | +0.16 | +0.05 | +0.27 | −2.39 | −1.26 |
| Intermediate momentum | −0.00294 | −1.86 | +0.08 | −0.76 | −0.20 | +0.11 | −2.63 |
| 52-week high | +0.02147 | +1.52 | +0.05 | −2.44 | +0.16 | −0.68 | −1.40 |

Daily reversal increased annual traded notional from 23.0 to 37.0 times equity. It beat the control by 1.12 points without fees and 0.24 points at 5 bp. Intermediate momentum's earlier +0.02372 measured standalone residual IC over 248 dates. The matched combined forecast lost accuracy. Its top third returned 33.21 bp per decision versus 36.87 for the control, despite better middle-third returns. The high feature improved ideal selection but was sensitive to delays in reusing sale proceeds. This is a historical settlement sensitivity, not an estimate of future fills.

## Fixed adjustment

Weights are ascending midrank divided by 45 across the nine ETFs. Retain each position within two percentage points of its target after initial entry. Use the existing whole-share reservation and strict price-limit rules. Close weights can drift and actual cash can remain idle. The 20% maximum applies to targets only.

| Model | Original CAGR | Buffered CAGR | Original → buffered drawdown | Annual notional / NAV |
|---|---:|---:|---:|---:|
| Reduced control | 13.67% | 13.28% | 16.40% → 16.70% | 23.0 → 11.3 |
| Daily reversal | 12.41% | 11.89% | 16.62% → 15.43% | 37.0 → 16.7 |
| Intermediate momentum | 11.04% | 14.35% | 16.06% → 15.29% | 23.4 → 9.8 |
| 52-week high | 12.27% | 14.02% | 20.33% → 16.52% | 26.9 → 12.5 |

At 15 bp per side the passive SPY reference returned 11.48% annualized. The simple reduced control retaining incumbents through rank four returned 17.40% with 15.94% drawdown. Keep it as a challenger in any forward comparison. Do not select that historical winner retrospectively.

Only intermediate momentum and high passed the frozen adjustment screen. Their paired 95% descriptive intervals for stressed CAGR improvement versus buffered control were [−2.49, +4.56] and [−0.67, +2.21] percentage points. Both include zero. No confirmation or tier admission. Withhold reversal. The stock studies and original forecast screens are unchanged.

## Reproduction

Use the project's single-thread Python runtime from the repository root, with the worker idle in pause mode and active temperature monitoring. Run micro/translation.py then micro/check_translation.py. This checks exact prior IC and stressed accounts, validates the zero-cost T+2 oracle against panel.portfolio, and compares the complete report to translation_result.json. The standalone research_target function consumes scores in the frozen panel order. Apply cash reservation before any simulated fill. See TRANSLATION.md for the original plan.
