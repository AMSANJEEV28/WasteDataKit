# Waste Data Quality Score

WDQS is an exploratory index. For each available dimension compute 100 × numerator / denominator. Divide the sum of weighted scores by the sum of weights of measurable dimensions. A zero denominator makes a dimension unavailable. An empty dataset or no positively weighted measurement gives no score.

| Dimension | Default | Numerator | Denominator |
| --- | ---: | --- | --- |
| Completeness | 0.25 | Observed cells including genuine zeros, excluding tracked imputations | Applicable mapped source cells excluding structural inapplicability |
| Validity | 0.20 | Passing validity checks | Evaluated validity checks |
| Consistency | 0.20 | Passing cross-field checks | Evaluated consistency checks |
| Uniqueness | 0.15 | Distinct complete declared keys | All rows with a complete declared key |
| Standardisation | 0.10 | Canonical name exposures and eligible values in the requested representation | Observed recognised field exposures plus relevant dates, materials and units |
| Geospatial validity | 0.10 | Passing spatial checks | Evaluated spatial checks |

A field exposure counts an observed cell under a recognised or proposed heading. A date, material or quantity may contribute an additional value-level assessment. Unknown free-form columns can affect completeness without entering the format check. A declared key is an assertion of uniqueness. Four complete copies of the same key have one distinct value and three excess rows. Without a key this dimension is withheld. Semantic candidates alone never establish excess copies.

## Interpret a comparison

The baseline uses the source spelling and representation with the same safely interpreted evidence for applicable validation checks. Its purpose is to avoid rewarding parsing simply for making a check executable. Reviewed changes trigger a new comparison against the pre-decision source. The baseline is conditional on the active mapping and selected fields. Changing the schema, denominator or policy changes the question.

Read `counts`, `effective_weights`, `weight_coverage_pct`, `skipped`, `critical_unresolved` and `retained_pct` alongside the score. The number of checks can exceed the row count. Analytical completeness includes tracked estimates. Observed completeness subtracts them. Exclusions always require a population warning. Inspect actual denominators even when `compare()["comparable"]` is true, which checks only row exclusion and dimension availability.

The configured illustrative bands start at 90, 75, 60, 40 and 0. A high score may coexist with substantial errors, a low assessed share or a false unit label. Missing source fields cannot be detected by the completeness fraction alone. Declare required fields and inspect issues separately.
