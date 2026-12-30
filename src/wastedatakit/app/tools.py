"""Synthetic generator, experiment runner, configuration and guidance."""

import tempfile
from datetime import date

import streamlit as st

import wastedatakit as w
from wastedatakit.app.common import (
    S,
    archive,
    bar,
    csv_download,
    display,
    install,
    process,
    strip,
    web_config,
    yaml_config,
)
from wastedatakit.benchmarks import ALGORITHMS, run_benchmarks
from wastedatakit.exceptions import ConfigurationError
from wastedatakit.synthetic import CATEGORIES, RATES


def generator():
    st.caption("All observations are fictional. Keep labels outside the analysis workspace.")
    a, b, c = st.columns(3)
    size = a.number_input("Clean rows", 1, 100000, 500)
    villages = b.number_input("Villages", 1, 1000, 5)
    seed = c.number_input("Random seed", 0, 2**32 - 1, 42)
    grain = a.selectbox("Observation grain", ["village_day_category", "trip_category"])
    start = b.date_input("First day", date(2025, 1, 1))
    finish = c.date_input("Optional last day", None)
    labels = st.multiselect("Waste categories", CATEGORIES, CATEGORIES)
    with st.expander("Village profiles"):
        a, b = st.columns(2)
        households = a.number_input("Expected households per village", 1, 10000, 180)
        coverage = b.slider("Coverage", 0.01, 1.0, 0.85)
        mass = a.number_input("Daily kg per person", 0.001, 100.0, 0.36)
        capacity = b.number_input("Vehicle capacity (kg)", 1.0, 100000.0, 250.0)
        spatial = a.checkbox("Include geography", True)
        ops = b.checkbox("Include operations", True)
    with st.expander("Independent disturbance probabilities"):
        rates = {}
        for i, (name, v) in enumerate(RATES.items()):
            if i % 3 == 0:
                cols = st.columns(3)
            rates[name] = cols[i % 3].slider(
                name.replace("_", " ").title(), 0.0, 1.0, float(v), key="inject" + name
            )
    if st.button("Generate fictional data", type="primary"):
        S.generated = w.generate_synthetic(
            size,
            villages,
            seed,
            rates=rates,
            grain=grain,
            start=str(start),
            end=str(finish) if finish else None,
            categories=labels,
            households=households,
            coverage=coverage,
            kg_per_capita=mass,
            capacity=capacity,
            spatial=spatial,
            operational=ops,
        )
        with tempfile.TemporaryDirectory() as tmp:
            S.generated.export(tmp)
            S.synthetic_zip = archive(tmp)
    if "generated" in S:
        s = S.generated
        strip(
            [
                ("Clean", len(s.clean)),
                ("Corrupted", len(s.corrupted)),
                ("Ledger events", len(s.ground_truth)),
            ]
        )
        st.json(s.metadata["realised_rates"])
        display(s.corrupted, 10)
        st.download_button(
            "Download clean, corrupted, ledger and settings", S.synthetic_zip, "synthetic.zip"
        )
        if st.button("Load corrupted records only"):
            install(
                s.corrupted.copy(),
                "Synthetic · seed " + str(s.config["seed"]),
                w.Config.resolve(
                    general={"observation_grain": s.config["grain"]},
                    geo={"source_crs": "EPSG:4326"},
                ),
            )


def benchmarks():
    st.caption(
        "Synthetic evaluation only. Experiments run once per explicit request. Use the CLI for extended runs."
    )
    preset = st.radio("Protocol", ["Quick", "Standard", "Custom"], horizontal=True)
    size = 100 if preset == "Quick" else 500
    selected = "ABC" if preset == "Quick" else "ABCDEFGH"
    rates = [0.03] if preset == "Quick" else [0.01, 0.03, 0.05]
    methods = ALGORITHMS
    seeds = [42]
    if preset == "Custom":
        size = st.number_input("Evaluation size", 100, 10000, 250)
        selected = "".join(st.multiselect("Experiments", list("ABCDEFGH"), ["A", "B", "C"]))
        seeds = [int(v) for v in st.text_input("Seeds separated by commas", "42").split(",")]
        repeats = st.number_input("Repetitions per seed", 1, 5, 1)
        seeds = list(dict.fromkeys(s + j for s in seeds for j in range(repeats)))
        rates = st.multiselect("Disturbance rates", [0.01, 0.03, 0.05, 0.1, 0.2], [0.03])
        methods = st.multiselect("Algorithms", ALGORITHMS, ALGORITHMS)
    st.write(
        "A Detection · B Corrections · C Anomalies · D Imputation · E Weight sensitivity · F Scaling · G Forecasting · H Ablation"
    )
    if st.button("Run synthetic benchmark", type="primary"):
        if not selected or not rates or len(seeds) > 10:
            raise ConfigurationError("Select experiments, rates and at most ten seeds.")
        from time import perf_counter

        start = perf_counter()
        status = st.empty()
        with st.spinner("Computing synthetic metrics…"), tempfile.TemporaryDirectory() as tmp:
            S.bench = run_benchmarks(
                [size], seeds, selected, rates, methods, output=tmp, progress=status.info
            )
            S.benchzip = archive(tmp)
        status.empty()
        S.runtime = perf_counter() - start
    if "bench" in S:
        df = S.bench
        st.write(f"Completed in {S.runtime:.2f} seconds")
        test = st.selectbox("Results", list(df.experiment.unique()))
        part = df[df.experiment == test].dropna(axis=1, how="all")
        display(part)
        metrics = [
            k
            for k in [
                "precision",
                "recall",
                "f1",
                "accuracy",
                "recovery",
                "mae",
                "rmse",
                "score",
                "runtime",
                "peak_python_mb",
            ]
            if k in part
        ]
        if metrics:
            key = st.selectbox("Metric", metrics)
            bar(part.groupby("method")[key].mean().dropna().head(15), "Mean by method", key)
        csv_download(part, "experiment.csv")
        st.download_button("Download raw and aggregate results", S.benchzip, "experiments.zip")


def configuration():
    st.caption(
        "Edit all settings below. Uploaded YAML cannot reference local files. Attach polygons separately. Row decisions apply to the active source only."
    )
    incoming = st.file_uploader("Import YAML", type=["yaml", "yml"])
    config = st.text_area(
        "Resolved pipeline settings",
        incoming.getvalue().decode() if incoming else yaml_config(),
        height=485,
        key="editor" + str(S.generation) + str(incoming.name if incoming else ""),
    )
    if st.button("Validate and preview settings", type="primary"):
        value = web_config(config)
        if "r" in S:
            value.geo.boundary = S.cfg.geo.boundary
            value.geo.zones = S.cfg.geo.zones
            process(value, True)
        else:
            if value.decisions:
                raise ConfigurationError("Load the source before applying review decisions.")
            S.cfg = value
            S.generation += 1
            st.success("Defaults saved for this session.")
    st.download_button("Export confirmed settings", yaml_config(), "pipeline_config.yaml")
    if st.button("Restore package defaults"):
        if "r" in S:
            process(w.Config(), True)
        else:
            S.cfg = w.Config()
            S.generation += 1
            st.rerun()


def docs():
    for title, body in {
        "Getting started": "Load one table in Import Data or use a synthetic sample. Select the observation grain, inspect column matches, review flagged rows and export the bundle before closing the browser.",
        "Formats and cleaning": "CSV, TSV, XLSX, JSON, JSON Lines, Parquet, GeoJSON, GeoPackage and zipped Shapefile sets are supported with extras. Use text cells for identifiers. Invalid dates stay unresolved. Title casing is opt-in.",
        "Materials and units": "Wet and dry describe streams. A material can be confirmed under Waste Categories. Generic quantities retain their measurement basis. The unit converter separates volume and mass unless a density and source are explicitly supplied.",
        "Validation and anomaly detection": "The rule catalogue lists evaluated, failed and skipped checks. IQR and robust scores measure distance from a reference distribution. Isolation Forest, LOF and DBSCAN identify unusual patterns. Abstentions stay unassessed. Check valid exceptional collections.",
        "Quality and features": "WDQS is the weighted mean of available dimensions. Check assessed weight and unresolved findings. Feature Engineering lists prerequisites, formula and units. Lagged features use earlier periods only.",
        "Geography": "Declare a CRS and upload valid polygons. OPZ assignment uses existing polygons. The local coordinate plot uses no map tiles. A point can touch multiple zones.",
        "Privacy and reproduction": "Temporary data is session scoped. Delete it with Reset workspace. Exported records, review notes and raw logs may be sensitive. Save your source, layers, YAML, versions and seed. A remote deployment transmits data to its host.",
        "Limits": "Synthetic checks cannot validate field accuracy. A score can remain high despite important issues. Review original units, household definitions and period boundaries. See the repository documentation for detailed examples.",
    }.items():
        with st.expander(title):
            st.write(body)
    st.code(
        'import wastedatakit as wdk\nr = wdk.clean("datasets/examples/acceptance.csv")\nprint(r.summary())\nr.export("outputs")'
    )
    st.code(
        "wdk profile datasets/examples/acceptance.csv\nwdk clean datasets/examples/acceptance.csv --output reviewed",
        "bash",
    )


def about():
    st.subheader("WasteDataKit " + w.__version__)
    st.write(
        "An Open-Source Python Toolkit for Standardisation, Validation and Preprocessing of Heterogeneous Solid Waste Management Data"
    )
    st.write("A. M. Sanjeev · MIT License")
    st.write(
        "This development release grew from the data preparation needs of AI–GIS research on sustainable urban waste management. All bundled demonstration data is illustrative or synthetic. The quality score is exploratory."
    )
