"""Fictional data generation with an isolated, ordered corruption ledger."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .exceptions import ConfigurationError, ExportError
from .utils import dump, json_safe

RATES = dict(
    missing=0.10,
    duplicate=0.05,
    spelling=0.08,
    representation=0.10,
    wrong_unit=0.03,
    anomaly=0.03,
    coordinates=0.02,
    logical=0.05,
    date=0.02,
    column=0.0,
    case=0.15,
    whitespace=0.10,
)
LABELS = [
    "clean_row_id",
    "corrupted_row_id",
    "error_type",
    "column",
    "original_value",
    "corrupted_value",
    "injection_method",
    "expected_action",
    "auto_justified",
    "seed",
]
CATEGORIES = ["Organic", "Plastic", "Paper and cardboard", "Glass", "Metal"]


@dataclass
class Synthetic:
    clean: pd.DataFrame
    corrupted: pd.DataFrame
    ground_truth: pd.DataFrame
    config: dict
    metadata: dict

    def export(self, directory: str | Path, overwrite: bool = False) -> Path:
        path = Path(directory)
        path.mkdir(exist_ok=True, parents=True)
        if any(path.iterdir()) and not overwrite:
            raise ExportError("Use an empty synthetic output folder.")
        for name, df in [
            ("synthetic_clean", self.clean),
            ("synthetic_corrupted", self.corrupted),
            ("ground_truth_errors", self.ground_truth),
        ]:
            df.to_csv(path / (name + ".csv"), index=False)
        (path / "generation_config.yaml").write_text(
            yaml.safe_dump(json_safe(self.config), sort_keys=False), encoding="utf8"
        )
        (path / "generation_metadata.json").write_text(dump(self.metadata), encoding="utf8")
        return path


def generate_synthetic(
    n_records: int = 1000,
    n_villages: int = 10,
    seed: int = 42,
    missing_rate: float | None = None,
    duplicate_rate: float | None = None,
    anomaly_rate: float | None = None,
    rates: dict | None = None,
    start: str = "2025-01-01",
    end: str | None = None,
    categories: list | None = None,
    households: int = 180,
    coverage: float = 0.85,
    kg_per_capita: float = 0.36,
    capacity: float = 250.0,
    spatial: bool = True,
    operational: bool = True,
    grain: str = "village_day_category",
    exception_rate: float = 0.01,
) -> Synthetic:
    """Generate coherent material-specific daily masses and controlled errors."""
    if (
        n_records < 1
        or n_villages < 1
        or households < 1
        or not 0 < coverage <= 1
        or min(capacity, kg_per_capita) <= 0
    ):
        raise ConfigurationError("Supply positive dimensions, coverage and capacity.")
    if grain not in ("village_day_category", "trip_category"):
        raise ConfigurationError("Choose village_day_category or trip_category.")
    cats = categories or CATEGORIES
    if len(set(cats)) != len(cats) or any(
        not str(k).strip() or str(k).lstrip()[0] in "=+-@" for k in cats
    ):
        raise ConfigurationError("Use unique plain-text category names.")
    params = {**RATES, **(rates or {})}
    for k, val in dict(
        missing=missing_rate, duplicate=duplicate_rate, anomaly=anomaly_rate
    ).items():
        if val is not None:
            params[k] = val
    if set(params) != set(RATES) or not all(
        0 <= x <= 1 for x in [*params.values(), exception_rate]
    ):
        raise ConfigurationError("Use recognised error types and rates in [0,1].")
    config = dict(
        n_records=n_records,
        n_villages=n_villages,
        seed=seed,
        rates=params,
        start=start,
        end=end,
        categories=cats,
        households=households,
        coverage=coverage,
        kg_per_capita=kg_per_capita,
        capacity=capacity,
        grain=grain,
        spatial=spatial,
        operational=operational,
        exception_rate=exception_rate,
    )
    rng = np.random.default_rng(seed)
    n = n_records
    pos = np.arange(n)
    group = pos // len(cats)
    batch = np.arange(group[-1] + 1)
    village = batch % n_villages
    vi = village[group]
    day = batch // n_villages
    if end and day[-1] > (pd.Timestamp(end) - pd.Timestamp(start)).days:
        raise ConfigurationError(
            "The period is too short for the requested records, villages and categories."
        )
    dates = pd.Timestamp(start) + pd.to_timedelta(day, unit="D")
    hh = np.maximum(1, rng.poisson(households, n_villages))
    pop = hh + rng.poisson(3 * hh)
    rate = rng.lognormal(np.log(kg_per_capita), 0.18, n_villages)
    fraction = rng.dirichlet(np.linspace(5, 1, len(cats)), n_villages)
    mix = np.vstack([rng.dirichlet(fraction[v] * 50 + 0.2) for v in village])
    served = rng.binomial(hh[village], coverage)
    seasonal = 1 + 0.1 * np.sin(2 * np.pi * dates.dayofyear.to_numpy() / 365)
    total = pop[village] * rate[village] * seasonal * rng.lognormal(0, 0.12, len(batch))
    exceptional = rng.random(len(batch)) < exception_rate
    total[exceptional] *= 3
    generated = np.round(total[group] * mix[group, pos % len(cats)], 3)
    mass = np.round(generated * served[group] / hh[vi], 3)
    count = np.maximum(1, np.ceil(mass / capacity)).astype(int)
    if grain == "trip_category" and (count > 1).any():
        raise ConfigurationError("Increase capacity to fit single-trip observations.")
    names = [f"Synthetic village {i + 1:03}" for i in range(n_villages)]
    record = [f"SYN-{i + 1:07}" for i in pos]
    clean = pd.DataFrame(
        dict(
            record_id=record,
            trip_id=[f"T{i + 1:07}" for i in pos],
            observation_grain=grain,
            village_name=np.array(names)[vi],
            collection_date=dates.strftime("%Y-%m-%d").to_numpy()[group],
            waste_category=np.array(cats)[pos % len(cats)],
            waste_quantity=mass,
            quantity_unit="kg",
            measurement_basis="collected",
            waste_generated_kg=generated,
            population=pop[vi],
            household_count=hh[vi],
            households_registered=hh[vi],
            households_served=served[group],
            households_missed=hh[vi] - served[group],
            households_segregating=rng.binomial(served, 0.6)[group],
            reporting_days=1,
        )
    )
    if operational:
        clean["waste_collected_kg"] = mass
        clean["waste_recycled_kg"] = np.round(mass * rng.beta(2, 5, n), 3)
        clean["number_of_trips"] = count
        clean["vehicle_load_kg"] = mass
        clean["vehicle_capacity_kg"] = capacity
        clean["vehicle_type"] = np.where(vi % 2 == 0, "electric cart", "mini truck")
        clean["collection_cost"] = np.round(50 * count + mass * rng.lognormal(0.2, 0.18, n), 2)
        clean["currency"] = "INR"
        clean["facility_id"] = "SYN-MRF"
    if spatial:
        clean["latitude"] = 28.05 + rng.uniform(-0.035, 0.035, n)
        clean["longitude"] = 76 + 0.1 * (vi % 11) + rng.uniform(0.015, 0.085, n)
        clean["opz_id"] = [f"Z{i % 11 + 1:02d}" for i in vi]
    dirty = clean.copy()
    ledger = []

    def indices(kind, allowed=pos):
        return rng.choice(allowed, size=min(len(allowed), round(n * params[kind])), replace=False)

    def inject(kind, col, ix, new, safe=False):
        old = dirty.loc[ix, col].to_numpy().copy()
        dirty.loc[ix, col] = new
        for i, a, b in zip(ix, old, dirty.loc[ix, col]):
            if str(a) == str(b) or (pd.isna(a) and pd.isna(b)):
                continue
            ledger.append(
                (
                    record[i],
                    int(i),
                    kind,
                    col,
                    a,
                    b,
                    kind,
                    "standardize" if safe else "review",
                    safe,
                    seed,
                )
            )

    inject("missing", "waste_quantity", indices("missing"), np.nan)
    for kind, col, fn, safe in [
        ("spelling", "waste_category", lambda s: s.str.slice(0, 1) + s.str.slice(2), False),
        ("case", "waste_category", lambda s: s.str.upper(), True),
        ("whitespace", "village_name", lambda s: "  " + s + "  ", True),
    ]:
        ix = indices(kind)
        inject(kind, col, ix, fn(dirty.loc[ix, col]), safe)
    ix = indices("representation", pos[dirty.waste_quantity.notna()])
    inject("representation", "waste_quantity", ix, dirty.loc[ix, "waste_quantity"] * 1000, True)
    inject("representation", "quantity_unit", ix, "g", True)
    ix = indices("wrong_unit", pos[dirty.waste_quantity.notna()])
    inject(
        "wrong_unit",
        "quantity_unit",
        ix,
        np.where(dirty.loc[ix, "quantity_unit"] == "g", "kg", "g"),
    )
    ix = indices("anomaly", pos[(dirty.waste_quantity > 0) & ~exceptional[group]])
    inject(
        "anomaly",
        "waste_quantity",
        ix,
        dirty.loc[ix, "waste_quantity"] * rng.uniform(12, 50, len(ix)),
    )
    if spatial:
        inject("coordinates", "latitude", indices("coordinates"), 125.0)
    ix = indices("logical")
    inject("logical", "households_served", ix, clean.loc[ix, "household_count"] + 3)
    inject("date", "collection_date", indices("date"), "2025-02-31")
    dup = indices("duplicate")
    dirty = pd.concat([dirty, dirty.loc[dup]], ignore_index=True)
    for j, i in enumerate(dup):
        ledger.append(
            (
                record[i],
                int(n + j),
                "duplicate",
                "*",
                record[i],
                record[i],
                "copy corrupted row",
                "review",
                False,
                seed,
            )
        )
    if rng.random() < params["column"]:
        dirty.rename(columns={"waste_quantity": "Waste Qty"}, inplace=True)
        ledger.append(
            (
                None,
                -1,
                "column",
                "waste_quantity",
                "waste_quantity",
                "Waste Qty",
                "rename",
                "standardize",
                True,
                seed,
            )
        )
    truth = pd.DataFrame(ledger, columns=LABELS)
    actual = {
        k: truth[truth.error_type.eq(k)].corrupted_row_id.nunique() / (1 if k == "column" else n)
        for k in params
    }
    meta = dict(
        synthetic=True,
        clean_rows=n,
        corrupted_rows=len(dirty),
        realised_rates=actual,
        exceptional_indices=pos[exceptional[group]].tolist(),
        profiles=[
            dict(
                village=names[i],
                households=hh[i],
                population=pop[i],
                kg_per_capita=rate[i],
                composition=fraction[i].tolist(),
                schedule="daily",
                coverage=coverage,
                facility="SYN-MRF",
            )
            for i in range(n_villages)
        ],
        indexing="corrupted_row_id is zero-based position. -1 means the header. Duplicate events refer to the copied parent after cell changes.",
    )
    return Synthetic(clean, dirty, truth, config, meta)


def synthetic_geo(directory: str | Path) -> Path:
    """Write fictional polygons, facilities and survey points as WGS84 GeoJSON."""
    path = Path(directory)
    path.mkdir(exist_ok=True, parents=True)

    def write(name, features):
        obj = {
            "type": "FeatureCollection",
            "name": "Synthetic_" + name,
            "features": [
                {
                    "type": "Feature",
                    "properties": {"synthetic": True, **props},
                    "geometry": {"type": kind, "coordinates": coords},
                }
                for props, kind, coords in features
            ],
        }
        (path / (name + ".geojson")).write_text(json.dumps(obj, indent=2), encoding="utf8")

    def rect(a, b):
        return [[[a, 28], [b, 28], [b, 28.1], [a, 28.1], [a, 28]]]

    write("boundary", [({"name": "Fictional study area"}, "Polygon", rect(76, 77.1))])
    write(
        "zones",
        [
            (
                {"opz_id": f"Z{i + 1:02}"},
                "Polygon",
                rect(round(76 + i / 10, 1), round(76 + (i + 1) / 10, 1)),
            )
            for i in range(11)
        ],
    )
    write("facilities", [({"facility_id": "SYN-MRF"}, "Point", [76.55, 28.04])])
    write(
        "collection_points",
        [({"opz_id": f"Z{i + 1:02}"}, "Point", [76.05 + i / 10, 28.05]) for i in range(11)],
    )
    write(
        "households",
        [
            ({"household_id": f"SYN-H{i + 1:03}"}, "Point", [76.04 + i / 10, 28.025])
            for i in range(11)
        ],
    )
    pd.DataFrame(
        [
            ("P1", 28.05, 76.05, "Z01"),
            ("P2", 28, 76.05, "Z01"),
            ("P3", 27.8, 76.1, "Z01"),
            ("P4", 28.05, 76.22, "Z01"),
            ("P5", None, 76.4, None),
            ("P6", 143, 76, None),
            ("P7", 28.05, 76.05, "Z01"),
            ("P8", 28.05, 76.1, "Z02"),
        ],
        columns=["record_id", "latitude", "longitude", "opz_id"],
    ).to_csv(path / "survey.csv", index=False)
    return path
