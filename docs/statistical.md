# Statistical anomaly detection

Anomaly screening is opt-in. For generic mixed-unit quantities, use converted `quantity_kg`. Choose a comparison group at the same grain. Inspect `reference_n`, the median, individual scores, threshold descriptions and the skipped-method reasons.

| Method | Flag criterion |
| --- | --- |
| threshold | Outside the minimum or maximum supplied by the analyst |
| iqr | Below Q1 − k × IQR or above Q3 + k × IQR, with k = 1.5 by default |
| zscore | Absolute deviation from the mean divided by population standard deviation exceeds the cutoff |
| mad | Absolute deviation from the median divided by the median absolute deviation exceeds the cutoff |
| modified_zscore | 0.6745 times the MAD ratio exceeds the cutoff |

Thresholds can operate without a statistical reference group. The default group minimum for fitted screens is eight rows. Zero dispersion in the relevant statistic causes abstention. MAD and modified Z share the default 3.5 cutoff on distinct scales. Choose an appropriate policy and record it.

`flagged` is missing when no method could vote. When methods execute, the consensus is votes divided by executed methods. The default threshold of 0.5 includes ties. Inspect the number of votes before interpreting apparent agreement.
