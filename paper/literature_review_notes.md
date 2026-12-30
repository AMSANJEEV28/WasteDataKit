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
