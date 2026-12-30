# Weight sensitivity

`wdk.sensitivity(result.quality_after, draws=500, seed=42)` returns scenario scores, simulated scores, descriptive statistics and band proportions. The default scenarios include equal weights, proposed weights and completeness-, validity- and spatial-dominant variants. The dominant raw weight is set to one before re-normalisation. A custom dictionary uses the six names in the configuration.

One-at-a-time scenarios multiply each starting weight by 0.8 and 1.2. Change `perturbation` to change that fraction. The Dirichlet concentration vector defaults to twenty times the proposed weights in completeness, validity, consistency, uniqueness, standardisation and geospatial validity order. Pass positive `alpha` values to specify another distribution. Each draw is renormalised over the measurable subset.

For ranking stability use `wastedatakit.quality.ranking_stability` with a dictionary of site names to quality results. It uses a common seed and requires matching dimension sets. Verify comparable coverage, period, grain and rules first. This simulation describes decision sensitivity to weights. It supplies no sampling confidence interval for measurement error.
