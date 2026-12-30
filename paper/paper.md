---
title: "WasteDataKit: An Open-Source Python Toolkit for Standardisation, Validation and Preprocessing of Heterogeneous Solid Waste Management Data"
tags:
  - Python
  - solid waste management
  - data quality
  - reproducibility
  - geographic information systems
authors:
  - name: A. M. Sanjeev
bibliography: paper.bib
---

**Development manuscript for author review.** This draft describes local version 0.1.1rc1. Authorship details, research use, human validation and public development still require verification before submission.

# Summary

WasteDataKit is a Python package for examining heterogeneous solid waste records before analysis. The package retains the source table and records how field names, material descriptions, units and dates were interpreted. It links individual review findings to source rows and exposes the same operations through a Python API, a command line and a local Streamlit application. A synthetic generator and controlled evaluation scripts accompany the package.

# Statement of need

Small collection programmes can record household participation, collection trips and material receipts in separate spreadsheets. These tables may describe different events even when place, date and quantity agree. A measurement may be recorded as a mass, a volume or an uncalibrated container count. Material names can span scripts and local vocabularies. A field team that standardises these records needs to distinguish a justified unit conversion from an assumption about density, a likely repeated entry from a second trip, and a reporting gap from a confirmed zero.

The design was motivated by questions from *AI–GIS Based Decision Support System for Sustainable Urban Waste Management*, including the preparation of operational data for spatial decision support. The supplied eleven-zone geography is fictional. It serves as a reproducible test of spatial joins and ambiguous assignments.

# State of the field

Pandas provides tabular data operations [@pandas]. Pandera provides DataFrame schemas [@pandera], Great Expectations organises data validation around expectations [@gx], and OpenRefine supports interactive exploration and reconciliation [@openrefine]. Pint provides general physical unit handling [@pint]. Scikit-learn implements learning-based outlier and novelty detection [@sklearn]. GeoPandas provides geospatial joins [@geopandas]. In the waste domain, SwolfPy models environmental and economic questions in solid waste management networks [@swolfpy].

WasteDataKit brings together a particular set of preprocessing decisions for waste research. These include a hierarchy of material names separated from broad streams, conditional checks on stock and reporting boundaries, and review of ambiguous spatial assignments. The toolkit uses existing numerical and geographic libraries. Its conversion vocabulary is a finite table of explicitly allowed units. The current literature review is selective. No priority, comparative superiority or comprehensive coverage is claimed.

# Software design

A validated policy describes the input, observation grain, enabled stages and decision parameters. The engine creates a source snapshot and an internal row key. Exact material aliases can produce a canonical classification, while approximate matches remain proposals. Explicit quantities such as 12,000 g can be expressed as 12 kg. A volume contributes an estimated mass only when a density and its source have been declared. The data model keeps generation, collection, processing and disposal separate.

A catalogue of 75 rules links each check to its prerequisites and review guidance. Eligibility masks keep insufficient information out of passing-check denominators. Review evidence includes candidate group members and conflicting fields. User decisions can be replayed against the same ordered input. Optional screening methods return individual decisions, contextual sample sizes and abstention reasons. Spatial functions validate coordinate systems and classify points relative to local boundaries and existing operational zones.

The exploratory Waste Data Quality Score combines observed completeness, validity, consistency, declared-key uniqueness, standardisation and spatial validity. It renormalises weights over measurements that have positive denominators. The output includes the available share of configured weight, separate imputation coverage and open critical findings. The reporting layer produces local tables, an audit, a policy and a file manifest. Weight perturbations and Dirichlet draws allow an analyst to inspect sensitivity to the scoring policy.

# Research impact statement

The present evidence consists of executed software tests, controlled synthetic examples and compatibility checks with two public registers. No external adoption, field validation or independent research impact has yet been established. Proposed applications include comparing how ambiguous entries affect operational planning zone totals and testing the effect of unit normalisation on downstream predictions.

A small illustrative run highlights a failure mode. In the seeded 100-record example, 13 quantity changes were attempted across 26 altered source positions. Ten recovered the reference mass and three failed because a syntactically valid label implied a different mass. Thirteen positions were left unresolved. In a 20-observation forecasting holdout, deterministic preprocessing yielded a mean absolute error of 14.05 kg compared with 14.05 kg for the generic baseline when rounded to two decimals. The unrounded comparison slightly favoured the generic baseline. These outcomes do not establish general predictive benefit.

The Indian parliamentary annexure [@cpcb_annex] contains three daily waste rates for each of 36 jurisdictions. We checked that 105 single numeric rates agreed with a separate integer conversion, retained two unreported values and left one compound entry unresolved. An independent municipal dataset [@dsny_monthly] provided 16 complete months across 59 districts. For three forecast dates, we trained on earlier outcomes outside each held-out borough. Ridge with lagged history recorded a mean absolute error of 138.41 source tons over 177 predictions, compared with 145.78 for repeating the current value. It had a lower error on only seven of the fifteen borough-by-date splits. This comparison varies feature sets and models. It cannot establish a causal cleaning benefit or the accuracy of the original measurements.

A post hoc analysis investigated plausible incorrect labels missed by deterministic conversion. The optional screen compares a positive converted mass to the median of other eligible measurements within a village and standardised material. It flags ratios compatible with a specified factor or its inverse. In two additional synthetic seeds across three sizes it flagged 291 of 390 wrong labels, with two false flags. About 80% of original positions were assessable. The experiment uses deliberately simulated kilogram and gram exchanges, and has no independent labels from field operations. The screen does not correct the reading.

# Limitations and availability

Local conventions, data capture and reporting boundaries require analyst input. Uncertainty about labels survives dimension checking. Scores can remain high when few dimensions are assessed. The implementation holds the source and processed data in memory. The [MIT-licensed source, test fixtures and evaluation protocols](https://github.com/AMSANJEEV28/WasteDataKit) are available on GitHub. A permanent archival release identifier has yet to be established.

# AI usage disclosure

OpenAI Codex, based on GPT-6, generated substantial portions of the implementation, tests, example data, documentation, analysis scripts and this draft from the supplied project specification. A more precise model snapshot was unavailable. Automated tests, executed notebooks, build tests, browser checks, output inspection and synthetic experiments informed revisions. Human review of all generated material, the final scientific decisions and the author's approval remain outstanding. This disclosure must be updated by the human author before submission.

# Acknowledgements

Funding, relevant contributions and acknowledgements have yet to be confirmed by the author.

# References
