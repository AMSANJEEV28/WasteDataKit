# Decisions

1. A preserved source and a new positional row ID allow tracing when external identifiers are missing or repeated. A saved decision digest prevents accidental replay on a different ordered table. Retain a copy of the input because recovery is table-level.
2. Use a finite auditable unit vocabulary with explicit base factors and dimensional checks. This version uses a local YAML table instead of requiring a general conversion engine such as Pint. It supports a narrower vocabulary. No silent regional interpretation is introduced.
3. Separate physical material, broad stream and operational meaning. Exact matches can resolve names. RapidFuzz proposes spellings. A review decision has an explicit origin and can be reused in a project dictionary.
4. A fixed execution order permits replay from the primary source. Per-column additions have column-level events, and edits to individual source values are logged at row level. Explicit retention policies can change the analysis population and require review.
5. Validation is vectorised where practical. The catalogue describes IDs and contexts. Conditions live in Python. Additional trusted Python rules cannot be supplied through file uploads. Missing prerequisites cannot count as successful checks.
6. The empirical status of WDQS is deliberately limited. Availability, effective weights, exclusions, counts and critical findings are reported independently. A missing dimension has no effective contribution. Stable default weights support comparisons with alternative scenarios.
7. The web app is bundled with the wheel and delegates analysis to the package. One Streamlit session owns its temporary directory. Direct coordinate plots avoid remote map services. Plotly handles interaction and Matplotlib handles static graphics.
8. Jinja2 and WeasyPrint share an HTML template for offline and A4 output. Native Pango is a deployment constraint. Local Indic fonts allow proper shaping without shipping unlicensed fonts.
9. Validation uses a controlled simulator and a separate event ledger. The downstream comparison uses a future observation as a held-out target. Failed corrections and unfavourable model comparisons remain visible.
10. A research candidate should have public development, field testing and maintainer review before wider release. Workflow definitions build and verify without publishing. The source tree uses topic-level modules rather than empty structural files.

## Private 0.1.1rc1

The verified 0.1.0 snapshot remains intact. The candidate keeps the same name and accepts existing policies. Calendar handling is opt-in. The label experiment showed why restricting all inputs to kg is unsafe for legitimately mixed units. A separate retrospective comparison now produces review evidence without changing mass or the quality score. The 75 rule identifiers are unchanged. New unit, number and calendar logic uses rule revision 0.1.1. No hosting, public upload or submission is enabled.

## 0.2.0.dev1 · Event support and short histories

The regular minimum remains eight. Reducing it indiscriminately gives an uncertain reference more influence. The additional policy requires an explicit source event identity and at least four other events so every omission leaves at least three. These are experimental design choices. Identical converted masses with one event key contribute one vote. Differing masses for that key give no vote. Output rows and review decisions retain their own WDK identifiers.

The smallest and largest median after one further omission come from dropping an extreme peer. Order statistics yield these endpoints after one sort per group. The test checks the entire interval. Keeping the ratio within a single review band guards against a decision that depends on one reading. Systematic errors, unrecognised copies and legitimate extreme values remain risks.

## 0.2.0.dev2 · Recorded units and reporting populations

Relative comparisons missed a uniform unit error in an earlier simulated register. A separate dated rule can detect such a disagreement if its source is correct. It applies to the entered value, which can differ from a display. Unknown instruments and dates produce abstentions. A disagreement preserves the measurement for inspection and withholds the derivation. The feature stays off by default because stale rules produced false alarms. Evidence references belong in the exported policy. Preserve the original register separately.

For public rates we retain compound text instead of selecting a convenient number. Each outcome has its own eligible generation denominator. To show the consequence of changing populations we also report the diagnostic using all generation. The published total is kept separate so neither analytical choice silently substitutes for the agency's own total.

## 0.2.0.dev3 · Using the study on another population

Keep the source-specific long-form analysis and its checksums frozen. A separate wide-table function handles a different number of areas, outcomes and reporting periods. The paper workflow compares its results with both frozen outcomes. Select the outcome explicitly because collection and processing have different coverage. A zero outcome is valid. A nonpositive generation figure cannot support the denominator policy used here. Withhold the all-area diagnostic if the supplied generation frame is incomplete. Leave the primary quality score independent of this calculation.
