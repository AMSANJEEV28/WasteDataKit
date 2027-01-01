"""Safe previews for cleaning, taxonomy, validation and missing values."""

import pandas as pd
import plotly.express as px
import streamlit as st
import yaml

import wastedatakit as w
from wastedatakit.app.common import (
    S,
    bar,
    csv_download,
    dimensions,
    display,
    fmt,
    issue_note,
    plot,
    process,
    propose,
    strip,
    yaml_config,
)
from wastedatakit.config import STRATEGIES
from wastedatakit.preprocessing.categories import taxonomy
from wastedatakit.preprocessing.columns import SCHEMA
from wastedatakit.utils import ID, parse_yaml


def health():
    r = S.r
    q = r.quality_before
    strip(
        [
            ("Original WDQS", fmt(q.get("score"))),
            ("Dimensions", len(q.get("applicable", []))),
            ("Failed checks", int(r.validation_results.rules.failed.sum())),
            ("Skipped rules", q.get("skipped", "—")),
        ]
    )
    issue_note(r)
    dimensions(r)
    issues = r.unresolved_issues
    if len(issues):
        a, b = st.columns(2)
        with a:
            bar(issues.severity.value_counts(), "Severity", "Findings")
        with b:
            bar(issues.column.value_counts().head(8), "Most flagged fields", "Findings")
        selected = st.selectbox("Inspect a finding", issues.rule_id.unique())
        subset = issues[issues.rule_id == selected]
        display(subset)
        display(r.cleaned_data[r.cleaned_data[ID].isin(subset[ID])])
    meta = r.run_metadata["profile"]
    bar(
        pd.Series({k: v["missing"] for k, v in meta["fields"].items()}).nlargest(10),
        "Missing source cells",
        "Cells",
    )
    for k in ("village_name", "collection_date"):
        if k in r.cleaned_data:
            rate = (
                r.cleaned_data[ID].isin(r.flagged_records[ID]).groupby(r.cleaned_data[k]).mean()
                * 100
            )
            bar(rate.nlargest(10), "Review rate by " + k, "%")


def studio():
    cfg = S.cfg.model_dump()
    st.caption(
        "Every preview starts from the preserved source. Settings become active after confirmation. The detailed controls are on the corresponding processing pages."
    )
    options = [
        ("columns", "auto_detect", "Map columns", "Source headings"),
        ("general", "normalize_text", "Normalise text", "Administrative and material fields"),
        ("categories", "enabled", "Map waste materials", "Waste category"),
        ("units", "enabled", "Convert units", "Quantity and an explicit unit"),
        ("dates", "enabled", "Parse dates", "Date or time fields"),
        ("general", "numerical", "Parse numbers", "Recognised measures"),
        ("missing", None, "Estimate missing values", "Explicit field and method"),
        ("duplicates", "enabled", "Find duplicates", "Comparable measurements or keys"),
        ("validation", "enabled", "Apply domain rules", "Eligible rule inputs"),
        ("anomaly", "enabled", "Detect anomalies", "Numerical reference samples"),
        ("geo", "enabled", "Validate locations", "Coordinates or geometry"),
        ("features", "enabled", "Generate features", "Indicator-specific inputs"),
        ("quality", "enabled", "Measure quality", "Applicable dimensions"),
    ]
    for i, (section, key, label, need) in enumerate(options, 1):
        a, b = st.columns([1, 1.3])
        default = (
            cfg[section][key]
            if key
            else bool(cfg["missing"]["fields"] or cfg["missing"]["strategy"] != "flag")
        )
        enabled = a.toggle(f"{i:02d}   {label}", value=default, key=f"stage{i}_{S.generation}")
        if key:
            cfg[section][key] = enabled
        elif not enabled:
            cfg["missing"].update(fields={}, strategy="flag")
        elif not default:
            b.warning("Choose a field in Missing Data before estimating.")
        b.caption(need)
    cfg["general"]["title_case"] = st.checkbox(
        "Title case administrative names", cfg["general"]["title_case"]
    )
    choice = st.selectbox(
        "Numeric date order",
        ["Flag ambiguity", "Day first", "Month first"],
        index=[None, True, False].index(cfg["dates"]["dayfirst"]),
    )
    cfg["dates"]["dayfirst"] = {"Day first": True, "Month first": False}.get(choice)
    cfg["units"]["conflict_action"] = st.selectbox(
        "Competing unit sources",
        ["flag", "header", "field", "inline"],
        index=["flag", "header", "field", "inline"].index(cfg["units"]["conflict_action"]),
    )
    with st.expander("Reporting calendar and source unit checks"):
        st.caption(
            "Use the starting year for fiscal quarters and years. Keep explicit start/end columns separate."
        )
        fields = list(w.standardize_columns(S.raw, S.cfg.columns))
        current = cfg["dates"]["period_column"]
        period = st.selectbox(
            "Source period label",
            [None, *fields],
            format_func=lambda x: x or "Use existing dates",
            index=fields.index(current) + 1 if current in fields else 0,
        )
        cfg["dates"]["period_column"] = period
        if period:
            kinds = ["month", "quarter", "year"]
            cfg["dates"]["period_kind"] = st.selectbox(
                "Reporting frequency", kinds, index=kinds.index(cfg["dates"]["period_kind"])
            )
            cfg["dates"]["year_start_month"] = st.number_input(
                "First fiscal month", 1, 12, cfg["dates"]["year_start_month"]
            )
            cfg["dates"]["check_period_gaps"] = st.checkbox(
                "Check consecutive calendar periods", cfg["dates"]["check_period_gaps"]
            )
            if cfg["dates"]["check_period_gaps"]:
                cfg["dates"]["interval_days"] = None
                cfg["dates"]["group_by"] = st.multiselect(
                    "Fields defining a single time series",
                    fields,
                    default=[k for k in cfg["dates"]["group_by"] if k in fields],
                )
        else:
            cfg["dates"]["check_period_gaps"] = False
        allowed = st.text_input(
            "Permitted incoming units, comma separated",
            value=", ".join(cfg["units"]["allowed_source_units"]),
            help="Leave blank for all supported units. Unexpected units remain unresolved.",
        )
        cfg["units"]["allowed_source_units"] = [v.strip() for v in allowed.split(",") if v.strip()]
        st.caption(
            "Optional retrospective check for scale changes. Select comparable groups. Empty disables this review."
        )
        options = [k for k in S.r.cleaned_data if k != ID and not k.startswith("scale_")]
        cfg["units"]["scale_group_by"] = st.multiselect(
            "Compare unit scales within",
            options,
            default=[k for k in cfg["units"]["scale_group_by"] if k in options],
        )
        if cfg["units"]["scale_group_by"]:
            left, mid, right = st.columns(3)
            cfg["units"]["scale_minimum_peers"] = left.number_input(
                "Minimum other readings", min_value=2, value=cfg["units"]["scale_minimum_peers"]
            )
            cfg["units"]["scale_factor"] = mid.number_input(
                "Scale factor", min_value=1.01, value=cfg["units"]["scale_factor"]
            )
            cfg["units"]["scale_tolerance"] = right.number_input(
                "Tolerance multiplier", min_value=1.0, value=cfg["units"]["scale_tolerance"]
            )
            _event_controls(cfg["units"], fields)
            st.caption(
                "A flag asks for inspection. The original and converted measurements are retained."
            )
        else:
            cfg["units"].update(scale_event_keys=[], scale_sparse_minimum_peers=None)
    with st.expander("Dated weighing records"):
        saved = cfg["units"]["instrument_register"]
        active = st.checkbox("Check recorded units by instrument", value=saved is not None)
        if active:
            st.caption(
                "Use a verified rule for the recorded unit. A dial reading can differ from the register. Blank IDs and dates outside a rule will withhold mass. Use anonymous source references."
            )
            example = "id_column: instrument_id\ndate_column: collection_date\ndeclarations:\n  - instrument_id: '001'\n    valid_from: 2026-01-01\n    valid_to: 2026-12-31\n    units: [kg]\n    source: register-revision-1"
            content = st.text_area(
                "Instrument register in YAML",
                value=yaml.safe_dump(saved, sort_keys=False) if saved else "",
                placeholder=example,
                height=205,
            )
            st.caption(
                "Use separate date ranges for a change of unit. Clear the project default unit first. Preview the findings before confirmation."
            )
        else:
            cfg["units"]["instrument_register"] = None
    a, b = st.columns(2)
    if a.button("Preview selected operations", type="primary"):
        if active:
            cfg["units"]["instrument_register"] = parse_yaml(content)
        process(w.Config.model_validate(cfg), True)
    if b.button("Re-run confirmed pipeline"):
        process(S.cfg)
        st.rerun()
    if st.button("Preview defaults from source"):
        process(w.Config(), True)
    st.download_button("Save confirmed configuration", yaml_config(), "pipeline_config.yaml")


def _event_controls(units, fields):
    choices = [k for k in fields if k not in units["scale_group_by"] and k != ID]
    saved = units["scale_event_keys"]
    # Keep absent keys visible so a changed mapping cannot silently weaken the policy.
    choices.extend(k for k in saved if k not in choices)
    keys = st.multiselect(
        "Fields identifying one event within each group",
        choices,
        default=saved,
        help="Choose a slip ID or a combination that identifies an event. A repeated event "
        "with the same mass counts once. Leave empty for ordinary row comparisons.",
    )
    units["scale_event_keys"] = keys
    minimum = units["scale_minimum_peers"]
    if not keys or minimum <= 4:
        units["scale_sparse_minimum_peers"] = None
        st.caption("Short histories require an event key and a regular minimum above four.")
        return
    saved_minimum = units["scale_sparse_minimum_peers"]
    if st.checkbox("Check short histories", value=saved_minimum is not None):
        units["scale_sparse_minimum_peers"] = st.number_input(
            "Minimum other events for short histories",
            min_value=4,
            max_value=minimum - 1,
            value=min(saved_minimum or 4, minimum - 1),
        )
        st.caption(
            "A short history must support the same flag after omitting any one other "
            "event. A borderline comparison stays unassessed."
        )
    else:
        units["scale_sparse_minimum_peers"] = None


def categories():
    r = S.r
    c = S.cfg.categories
    t = taxonomy(c)
    d = r.cleaned_data
    if "category_match_method" in d:
        strip(
            [
                ("Source labels", d.waste_category_original.nunique()),
                ("Mapped", d.waste_category_standardized.notna().sum()),
                ("Review", d.category_review_required.sum()),
                ("Stream only", d.category_match_method.eq("stream").sum()),
            ]
        )
        a, b = st.columns(2)
        with a:
            bar(d.waste_category_original.value_counts().head(10), "Source descriptions")
        with b:
            bar(d.waste_category_standardized.value_counts().head(10), "Resolved materials")
        search = st.text_input("Find a description")
        m = r.category_mapping
        display(
            m[m.waste_category_original.astype(str).str.contains(search, case=False, regex=False)]
        )
        labels = d.waste_category_original.dropna().astype(str).unique()
        if len(labels):
            raw = st.selectbox("Confirm or reject an alias", labels)
            parent = st.selectbox("Material", list(t["materials"]))
            sub = st.selectbox("Subcategory", ["No subcategory", *t["materials"][parent]])
            a, b = st.columns(2)
            if a.button("Preview confirmed alias", type="primary"):
                propose(
                    {
                        "categories": {
                            "aliases": {raw: parent if sub == "No subcategory" else sub},
                            "rejected": [k for k in c.rejected if k != raw],
                        }
                    }
                )
            if b.button("Reject suggestion"):
                propose({"categories": {"rejected": [*c.rejected, raw]}})
        csv_download(m, "category_mapping.csv")
    else:
        st.info("Map a waste category and enable classification to inspect material matches.")
    with st.expander("Explore and edit the hierarchy"):
        st.json(t["materials"])
        custom = st.text_area(
            "Taxonomy YAML", yaml.safe_dump(t, allow_unicode=True, sort_keys=False), height=300
        )
        uploaded = st.file_uploader("Load a taxonomy", type=["yaml", "yml"])
        if st.button("Preview taxonomy"):
            source = parse_yaml(uploaded.getvalue().decode() if uploaded else custom)
            cfg = S.cfg.model_copy(deep=True)
            cfg.categories.custom = source
            process(cfg, True)
        st.download_button(
            "Download taxonomy",
            yaml.safe_dump(
                {**t, "aliases": {**t.get("aliases", {}), **c.aliases}}, allow_unicode=True
            ),
            "taxonomy.yaml",
        )


def rules():
    rules = S.r.validation_results.rules
    strip(
        [
            ("Registered", len(rules)),
            ("Enabled", rules.enabled.sum()),
            ("Evaluated", rules.evaluated.sum()),
            ("Failures", rules.failed.sum()),
        ]
    )
    subset = rules
    for col, k in zip(st.columns(4), ["scope", "severity", "status", "enabled"]):
        values = col.multiselect(k.title(), list(rules[k].unique()))
        if values:
            subset = subset[subset[k].isin(values)]
    display(subset[["rule_id", "name", "status", "failed", "evaluated", "severity"]])
    if len(subset):
        selected = st.selectbox("Rule details", list(subset.rule_id))
        st.json(S.r.explain_rule(selected))
    v = S.cfg.validation
    disabled = st.multiselect("Disabled rules", list(rules.rule_id), default=v.disabled)
    if disabled:
        st.warning(
            "Disabled checks reduce coverage. Verify the impact before interpreting the score."
        )
    a, b = st.columns(2)
    speed = a.number_input(
        "Maximum speed (km/h), zero disables", min_value=0.0, value=v.max_speed or 0.0
    )
    tolerance = b.number_input(
        "Mass tolerance (kg)", min_value=0.0, value=v.material_balance_tolerance_kg
    )
    fields = st.multiselect(
        "Required fields",
        list(dict.fromkeys([*v.required, *list(S.r.cleaned_data)])),
        default=v.required,
    )
    if st.button("Preview checks", type="primary"):
        propose(
            {
                "validation": dict(
                    disabled=disabled,
                    required=fields,
                    max_speed=speed or None,
                    material_balance_tolerance_kg=tolerance,
                )
            }
        )


def missing():
    r = S.r
    src = r.original_data
    report = w.missing_profile(src, S.cfg.general.markers)
    q = r.quality_after
    strip(
        [
            ("Missing cells", report["total"]),
            ("Observed %", fmt(q.get("observed_completeness"))),
            ("Analytical %", fmt(q.get("analytical_completeness"))),
            ("Structural", int(report["statuses"].eq("not_applicable").sum().sum())),
        ]
    )
    bar(report["columns"].missing.nlargest(12), "Missingness by source field", "Cells")
    display(report["columns"].reset_index())
    if len(src):
        plot(
            px.imshow(
                report["mask"].iloc[:100].T.astype(int),
                title="Missingness · first 100 rows at most",
                color_continuous_scale=["#e4eee9", "#A86406"],
                range_color=[0, 1],
                labels=dict(x="Row", y="Source field", color="Missing"),
            )
        )
    for key, frame in report["groups"].items():
        with st.expander("Completeness by " + key + " (%)"):
            display(frame.rename_axis("group_value").reset_index())
    st.subheader("Estimate one field")
    d = r.cleaned_data
    fields = [k for k in SCHEMA["numeric"] if k in d and k not in ("latitude", "longitude")]
    if not fields:
        st.info("No eligible numeric fields.")
        return
    k = st.selectbox("Estimate field", fields)
    m = st.selectbox("Method", STRATEGIES)
    groups = st.multiselect("Extra groups", list(d))
    predictors = st.multiselect("Multivariate predictors", [x for x in fields if x != k])
    min_n = st.number_input("Minimum observations", 1, 10000, S.cfg.missing.minimum_group_size)
    gap = st.number_input("Maximum consecutive gap", 1, 1000, S.cfg.missing.max_gap)
    value = st.number_input("Explicit constant", value=0.0) if m == "constant" else None
    st.caption(
        "Village, material and grain boundaries are respected automatically. Estimates retain a missingness indicator. Exclude targets from predictors."
    )
    if st.button("Preview estimates", type="primary"):
        propose(
            {
                "missing": dict(
                    fields={k: m},
                    group_by=groups,
                    predictors=predictors,
                    minimum_group_size=min_n,
                    max_gap=gap,
                    constant=value,
                )
            }
        )
    display(r.imputed_values)


def duplicates():
    r = S.r
    c = S.cfg.duplicates
    a, b = st.columns(2)
    keys = a.multiselect(
        "Declared unique key", [k for k in r.cleaned_data if k != ID], default=c.keys
    )
    mode = b.selectbox(
        "Comparison",
        ["semantic", "key", "exact", "near", "all"],
        index=["semantic", "key", "exact", "near", "all"].index(c.mode),
    )
    block = (
        st.multiselect("Block near comparisons by", list(r.cleaned_data), default=c.block_by)
        if mode in ("near", "all")
        else []
    )
    if st.button("Preview duplicate settings"):
        propose({"duplicates": dict(mode=mode, keys=keys, block_by=block, action="flag")})
    groups = r.duplicates
    if not len(groups):
        st.info("No candidate groups under the current policy.")
        return
    gid = st.selectbox("Evidence group", groups.group_id.unique())
    g = groups[groups.group_id == gid]
    display(g)
    members = r.cleaned_data[r.cleaned_data[ID].isin(g[ID])]
    display(members.set_index(ID).T.reset_index())
    csv_download(groups, "duplicate_groups.csv")
    if len(members) < 2 or g.review_status.eq("skipped").any():
        return
    keep = st.selectbox("Retain observation", list(members[ID]))
    choice = st.radio(
        "Decision",
        ["Legitimate repetition", "Exclude other copies", "Fill blank fields then exclude copies"],
        horizontal=True,
    )
    if st.button("Preview group decision", type="primary"):
        changes = list(S.cfg.decisions)
        if choice == "Legitimate repetition":
            for rid in members[ID]:
                for rule in ["WDK-068", "WDK-069", "WDK-070"]:
                    changes.append(dict(row_id=rid, action="legitimate", rule_id=rule, note=gid))
        else:
            if choice.startswith("Fill"):
                base_cols = list(w.standardize_columns(S.raw, S.cfg.columns))
                for k in base_cols:
                    known = members[k].dropna()
                    if (
                        len(known)
                        and known.astype(str).nunique() == 1
                        and pd.isna(members.loc[members[ID] == keep, k].iloc[0])
                    ):
                        changes.append(
                            dict(
                                row_id=keep,
                                action="correct",
                                column=k,
                                value=str(known.iloc[0]),
                                note=f"Merge {gid} from {list(members[ID])}",
                            )
                        )
            for rid in members[ID]:
                if rid != keep:
                    changes.append(
                        dict(
                            row_id=rid,
                            action="exclude",
                            note=f"{gid} retained {keep}",
                            retained=keep,
                        )
                    )
        propose({"decisions": changes})
