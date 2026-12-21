# 2021 matched baseline extension

Before scoring, freeze six BASELINE_PANEL definitions on PANEL_2021,
all 50 dates x 11 sectors. At 20 ET predict next open through sixth
open with cash, rank inside each sector and weight sectors then dates
equally. Preserve all 34 unknowns using stock_pair bounds. Recompute
observed outcomes independently and verify every complete sector-date
by midrank correlation. Apply original gates with 50 dates, 20000
four-date circular bootstrap draws seed 819, adjust across six new
tests. Compare signs against frozen 2022-23 values without replacing
older results. Static historical cohort, uncertain issuer continuity,
retrospective extension only. No trade or promotion.
