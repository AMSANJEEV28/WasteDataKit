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
    given-names: A. M.
    surname: Sanjeev
    affiliation: "1"
affiliations:
  - name: Independent Researcher, India
    index: 1
date: 2 January 2027
bibliography: paper.bib
---

# Summary

A collection register lists two loads of plastic. One weighs 12 kilograms and the other 12,000 grams. They have the same mass. Whether to count both depends on whether they came from separate trips. A researcher who loses the trip identifiers during cleaning may never be able to resolve the question.

WasteDataKit is an open-source Python library for preparing solid waste records for research. It keeps the source observations, converts quantities where the evidence permits, and identifies records that need a decision. Researchers can inspect which observations contributed to a comparison and why other observations were left out. A command-line interface and a local web application use the same processing rules. The software can run offline after installation.

# Statement of need

A household survey, a collection log and a facility receipt can each describe the same material at a different stage. A household may report how much it discarded, a driver how much was collected and a facility how much it received from several vehicles. Adding those quantities would count material repeatedly. Similarly, an empty cell can mean that a programme did not report an observation. Treating it as zero changes both the estimate and its interpretation.

These distinctions matter to environmental researchers, local authorities and community organisations preparing indicators or maps from records collected for operational purposes. A spatial planning exercise, for example, needs to distinguish an area with no reported collections from an area where a survey established that nothing was collected. This problem motivated the design after work on the M.Tech dissertation *AI–GIS Based Decision Support System for Sustainable Urban Waste Management*. The immediate research need is to make the link between an indicator, its eligible population and the original evidence inspectable when local measurement conventions change.

# State of the field

UN-Habitat's Waste Wise Cities Tool guides municipalities through data collection and assessment [@wact]. SwolfPy represents waste management processes for life-cycle assessment and optimisation [@swolfpy]. An analyst working between these stages may already have several registers and need to decide which records can legitimately enter a model.

The building blocks for that task are well established. pandas provides labelled tables and grouped operations [@pandas]. Pandera expresses checks on table structure and values [@pandera]. OpenRefine clusters similar strings for inspection [@openrefine]. Pint supports physical quantities and conversion [@pint]. A project can implement its own waste conventions using these tools. The difficulty is keeping decisions consistent across tasks. For example, classifying a trip as a duplicate can also change the set of comparable readings used to investigate an unusual mass.

WasteDataKit puts the waste-specific definitions and their consequences in one reusable library. A general unit converter cannot establish which unit a clerk recorded. A schema alone does not specify whether opening stock belongs in a material balance or what to do with two plausible zone assignments. Placing those policies in a separate package lets researchers change them together and replay them across interfaces, without imposing one reporting convention on a general-purpose library. The package uses pandas directly, with optional GeoPandas support for spatial operations [@geopandas] and scikit-learn for statistical learning [@sklearn].

# Software design

The researcher declares what one row represents and supplies a versioned processing configuration. The library assigns a row key while retaining the supplied identifiers. A snapshot supports comparisons with the original input. Retaining both versions increases memory use, a trade-off that allows an analyst to trace a decision back to a record even if its category or units change. The audit links decisions to the configuration and records the order of processing.

The material dictionary separates waste streams from materials. A label meaning dry waste, for instance, is insufficient evidence for plastic. Dictionary matches can be applied directly, while approximate spelling matches remain suggestions. Measurement conversion uses a finite vocabulary of units. A volume yields a mass estimate only under an explicit density policy with a recorded source. A dated instrument register can restrict the units allowed for a particular source and period. A discrepancy withholds the derived mass for review. The register must describe the unit entered in the table, which may differ from the scale display.

An optional comparison looks for readings close to a specified multiple or fraction of the median of other readings in a comparable group. Declared trip keys allow several copies of one slip to contribute once. With a short history the analyst can require the same conclusion after omitting any one other trip. If the conclusion changes, the result remains unresolved. This sacrifices detections in exchange for less dependence on an individual reference reading. A unit mistake shared by every trip will cancel in the ratio. A separate declaration can expose that mistake, but a stale declaration can introduce false alarms.

The 75 built-in checks distinguish failed tests from tests lacking prerequisites. For example, a stock balance needs a matched reporting boundary. The exploratory Waste Data Quality Score reports the share of configured weight that could be evaluated, alongside its weighted score. Observed completeness remains separate from completeness after imputation. These quantities describe the checks applied and cannot establish factual accuracy.

# Research impact statement

The [reproducible analysis](https://github.com/AMSANJEEV28/WasteDataKit/blob/main/docs/reporting-coverage.md) accompanying version 0.2.0.dev3 examines how reporting coverage changes a waste indicator. It uses the 2021–22 table for 36 Indian states and union territories published in a parliamentary annexure [@cpcb_annex]. Of 108 daily rates, 105 contained a single numeric value. Bihar had two unreported rates. Kerala's collection entry combined two numbers with a note about processing. The workflow preserves all three entries. A reusable comparison groups records by reporting period and identifies which jurisdictions contributed to each ratio.

For collection, 34 jurisdictions supplied both a numeric collection rate and a generation rate. Dividing their combined collection by their combined generation gives 95.85%. Retaining the same numerator but using generation from all 36 gives 91.09% (\autoref{fig:coverage}). The difference illustrates the effect of changing the denominator. The published aggregate uses a different numerator. Neither calculation replaces that aggregate or estimates collection in the omitted jurisdictions.

![Reporting coverage in the Indian annexure. Each pair holds the sum of usable collection or processing rates fixed. Circles use generation for the same reporting jurisdictions. Squares include generation from all 36.](figures/coverage.png){#fig:coverage width="100%"}

A second workflow uses monthly refuse records from New York City [@dsny_monthly]. It preserves two-part district identifiers and selects 16 complete months for a forecasting comparison. A partial month remains in the source and is excluded only from the balanced panel. The analysis pairs predictions for 177 district-months across three forecast dates. The comparison changes predictors and models, so it cannot isolate a benefit from cleaning.

These are project-led analyses using public observations. Separate synthetic experiments provide known unit errors for testing. Neither source supplies independently verified error labels, and external adoption has yet to be established.

# AI usage disclosure

OpenAI Codex, based on GPT-6, generated substantial portions of the code, tests, synthetic examples, documentation, analysis scripts and manuscript from the project specification. A more specific model snapshot was unavailable. Automated checks included regression tests, comparisons with separate source-level arithmetic, repeated execution of the studies and installation of the built package. Human review, editing and validation of all assisted outputs, confirmation of the core design decisions and verification of the complete tool history remain pending.

# Acknowledgements

The author received no financial support for WasteDataKit and declares no competing interests.

# References
