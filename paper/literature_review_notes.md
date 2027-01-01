# Related work and evidence boundaries

This is a targeted software scan conducted for the development draft, not a systematic review. Follow the primary documentation links when updating this comparison. The comparison describes functions and does not assess superiority.

| Resource | Relevant capability | Relationship to this implementation |
| --- | --- | --- |
| [pandas](https://pandas.pydata.org/docs/) | Tabular transformations | Direct dependency for frames and grouped processing. |
| [Pandera](https://pandera.readthedocs.io/en/stable/dataframe_schemas.html) | DataFrame schema checks | Potential baseline for the subset expressible through a schema. |
| [Great Expectations](https://docs.greatexpectations.io/docs/core/introduction/) | Expectations and data checks | Candidate comparison for reusable validation policies. |
| [OpenRefine](https://openrefine.org/docs) | Interactive cleaning and reconciliation | Compare human review workflows on the same tasks. |
| [Pint](https://pint.readthedocs.io/en/stable/) | General dimensional quantities | Candidate conversion reference for compatible physical units. WDK uses its own limited factor table. |
| [scikit-learn](https://scikit-learn.org/stable/modules/outlier_detection.html) | Detection and novelty estimation | Direct optional dependency. Record fit context and model settings. |
| [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.sjoin.html) | Spatial joins | Direct optional dependency. WDK adds review labels and declared operational-zone policies. |
| [SwolfPy](https://swolfpy-project.github.io/) and its [published article](https://onlinelibrary.wiley.com/doi/10.1111/jiec.13236) | Waste operations, life-cycle models and optimisation | Related environmental software with a different primary task. No integration or comparative performance study has been conducted. |

For a fuller review, search software registries and scholarly indexes for combinations of solid waste, collection registers, preprocessing, multilingual taxonomy, unit harmonisation, observation grain, contamination, GIS validation and data quality. Record exact queries, access dates, licence, version, supported grain and evaluation datasets. Include methods in languages relevant to a proposed deployment. Search for existing local government schemas and research tools before describing the contribution as novel. Verify new bibliographic metadata against primary sources.

## Sources used for the January 2027 revision

The [bibliography](paper.bib) records the sources cited in the short paper. The [Waste Wise Cities Tool](https://unhabitat.org/media/stories/un-habitat-launches-the-waste-wise-cities-tool-wact) provides an upstream data collection and assessment context. SwolfPy provides a downstream modelling example. WasteDataKit addresses a decision in between, where the analyst needs to inspect which records can be compared. A custom pandas and Pandera workflow could encode the same decisions. The design rationale for a separate library is to couple source evidence, waste definitions, derived-unit eligibility and replay across interfaces. No head-to-head superiority is claimed.

For data claims, inspect [the parliamentary annexure](https://sansad.in/getFile/annex/267/AU358_HZOAc7.pdf?source=pqars) and the [New York open data record](https://data.cityofnewyork.us/d/ebb7-mvp5) separately from the methodological literature. Use the exact archived inputs and record extraction dates. The two demonstrations use public records. No citation is evidence that its authors used or endorsed this package.
