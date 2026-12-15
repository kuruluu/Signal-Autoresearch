# Earlier stock cohort transfer, 2022

Freeze before retrieving market bars. Use the archived [October 6 2021
roster](https://github.com/datasets/s-and-p-500-companies/commit/bcced33a916862e79b6cc78069f9c987c3a7d246)
with 505 listings as a static historical universe. No later membership
filter. Assess missing names and aliases. This snapshot is not a daily
index reconstruction. 2022 market history has been used in other work,
including stock warmups. Treat as chronological transfer only.

Use raw SIP bars as of the roster date from January 4 2021 through
December 30 2022. Use corporate actions through March 31 2023 to check
late records for 2022 labels only. Exclude ambiguous identities rather
than splice unverified histories. Preserve exclusions. Verify exact dates,
sector membership, positive OHLC and volume and action conflicts.
Standard 252-session eligibility, $5 close and $1M prior dollar liquidity.
Decision dates every fifth session starting January 3 2022 with complete
t+6 windows. Same price-only predictors and total-return labels, missing
bounds, sector ranks, 12-date training minimum, 30-day embargo as
RANGE_RISK. Retain SPY stress rule and equal-sector scoring. Require
>=1% conservative loss improvement versus controls, positive halves and
positive quiet and high-stress gains with >=4 dates each. Use 5000
circular four-date blocks, centered upper p <=.05, seed 886. Report
matched alert advantages versus controls and direct range descriptively.
No pooling with 2023, no promotion. Audit inputs before testing.

## Coverage, forecast and matched alert review

Run range_2022_source.py --fetch once, then range_2022_panel.py and
range_2022.py with a guarded single-thread slot. The pinned roster is
the same one published before this year. All 505 names had bars, 14
had incomplete coverage. Exclude only based on history to date.
Seven successor mappings had matching CUSIPs. The action adapter
retained 15 successor records and skipped three dated before the
corresponding changes. The pinned hash covers both bars and actions.
49 formation dates produced 24,283 observed labels, 11 unresolved
exits and 21 corporate-action unknowns. These counts include training.

After the embargo, 32 dates remained from May 5 through December 15.
28 were above the trailing stress threshold. Conservative reduction
0.760%, observed 0.813%, centered p .0002. Lower gains were 0.689%
and 0.829% across halves, 0.603% quiet and 0.782% stressed. Four quiet
dates are sparse. The 1% practical requirement failed. The p-value is
at simulation resolution in a short selected sample. Treat as descriptive.

At equal alert counts the augmented rule gained 1.33 to 1.43 percentage
points over controls but lost 0.12 to 0.19 points versus range alone.
Replays agreed. Keep simple range as a magnitude comparator. Neither
a signed edge nor improved funded performance follows. Preserve this
sample as viewed. No strategy promotion or threshold change.
