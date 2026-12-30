import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.config import WEIGHTS
from wastedatakit.exceptions import ConfigurationError, InvalidUnitError
from wastedatakit.preprocessing.columns import match_columns
from wastedatakit.quality import ranking_stability, weighted
from wastedatakit.utils import parse_yaml


@pytest.mark.parametrize(
    "raw,value",
    [
        ("1,25,000", 125000),
        ("1,250.50", 1250.5),
        ("1.2e3", 1200),
        ("₹1,250", 1250),
        ("45%", 45),
        ("-15 kg", -15),
        ("0", 0),
    ],
)
def test_numbers(raw, value):
    assert w.parse_number(raw)["value"] == value


def test_notation_and_currency():
    assert w.parse_number("1.234,5", ",", ".")["value"] == 1234.5
    assert w.parse_number("2,54")["status"] == "invalid"
    assert w.parse_number("approximately 20kg")["status"] == "approximate"
    assert w.parse_number("1e999")["status"] == "infinite"
    assert w.parse_number("5–10 kg")["status"] == "range"
    assert w.parse_number(" ")["status"] == "missing"
    x = w.clean(
        pd.DataFrame({"collection_cost": ["₹1,250"], "slope_percent": ["45%"]})
    ).cleaned_data
    assert (
        x.currency.iloc[0] == "INR"
        and x.collection_cost.iloc[0] == 1250
        and x.slope_percent.iloc[0] == 45
    )


@pytest.mark.parametrize(
    "u,expected",
    [
        ("mg", 1e-6),
        ("grams", 0.001),
        ("quintals", 100),
        ("MT", 1000),
        ("lb", 0.45359237),
        ("oz", 0.028349523125),
    ],
)
def test_mass(u, expected):
    assert w.convert_value(1, u) == pytest.approx(expected)


def test_dimensions():
    for invalid in ["ton", "liter", "truck", "bag", "bins", "trips"]:
        with pytest.raises(InvalidUnitError):
            w.convert_value(1, invalid)
    assert w.convert_value(2, "ton", ton="metric") == 2000
    assert w.convert_value(1, "gallon", "liter", gallon="US") == pytest.approx(3.785411784)
    for u, t, v in [
        ("m3", "liter", 1000),
        ("ha", "km2", 0.01),
        ("m", "km", 0.001),
        ("h", "min", 60),
        ("wh", "kwh", 0.001),
    ]:
        assert w.convert_value(1, u, t) == pytest.approx(v)
    d = pd.DataFrame(
        {
            "waste_quantity": [
                "1,200 gm",
                "10 bags",
                "1.25 kg",
                "750g",
                "0.5 tonne",
                "500 ml",
                "2 quintals",
                "7-8 kg",
                "10 trucks",
            ]
        }
    )
    o = w.convert_units(d)
    assert o.quantity_kg.iloc[:5].fillna(-1).tolist() == [1.2, -1, 1.25, 0.75, 500]
    assert o.unit_status.iloc[5] == "volume" and pd.isna(o.quantity_kg.iloc[5])
    x = w.convert_units(
        d,
        allow_density_conversion=True,
        density=0.2,
        density_source="lab",
        uncertainty=0.02,
        factors_kg={"bags": 2},
    )
    assert x.quantity_kg.iloc[5] == 0.1 and x.unit_status.iloc[1] == "estimated"
    assert x.estimated_mass_uncertainty_kg.iloc[5] == 0.01
    with pytest.raises(InvalidUnitError):
        w.convert_units(d, target="trucks")


def test_mapping_conflict():
    d = pd.DataFrame(
        {
            "Weight (KG)": [1000],
            "unit": ["g"],
            "Village Name": ["a"],
            "gaon": ["b"],
            "Gram Panchayat": ["c"],
            "GPS Lat": [1],
            "MRF Distance (KM)": [100],
            "Total HH Covered": [5],
            "DateOfCollection": ["2026-01-01"],
        }
    )
    r = w.clean(d)
    x = r.cleaned_data
    assert x.unit_status.iloc[0] == "conflict" and pd.isna(x.quantity_kg.iloc[0])
    assert {
        "Village Name",
        "gaon",
        "gram_panchayat",
        "latitude",
        "distance_to_mrf_km",
        "households_served",
        "collection_date",
    } <= set(x)
    assert r.explain_rule("WDK-072")["failed"] == 1
    result = w.clean(
        d, units={"conflict_action": "field"}, columns={"mapping": {"gaon": "village_name"}}
    )
    assert result.cleaned_data.quantity_kg.iloc[0] == 1
    assert result.cleaned_data.village_name.iloc[0] == "b"
    other = w.standardize_columns(d, coalesce={"village_name": ["Village Name", "gaon"]})
    assert pd.isna(other.village_name.iloc[0]) and other.attrs["coalesce_conflicts"][
        "village_name"
    ] == [0]
    m = match_columns(pd.DataFrame(columns=["villag_name", "???"]))
    assert m.iloc[0].status in ("review", "high suggestion") and m.iloc[1].status == "unmapped"


@pytest.mark.parametrize(
    "label,expected",
    [
        ("प्लास्टिक", "Plastic"),
        ("காகிதம்", "Paper and cardboard"),
        ("கண்ணாடி", "Glass"),
        ("धातु", "Metal"),
        ("PET bottle", "Plastic"),
        ("veg peel", "Organic"),
        ("mobile charger", "Electronic waste"),
        ("paper waste", "Paper and cardboard"),
        ("broken bottle glass", "Glass"),
        ("Aluminium can", "Metal"),
    ],
)
def test_alias(label, expected):
    d = w.standardize_categories(pd.DataFrame({"waste_category": [label]}))
    assert (
        d.waste_category_original.iloc[0] == label
        and d.waste_category_standardized.iloc[0] == expected
    )


def test_ambiguity():
    labels = pd.DataFrame(
        {
            "waste_category": [
                "plastic and glass",
                "सूखा कचरा",
                "गीला कचरा",
                "Plstic",
                "PET bottle",
                "plastic container",
                "?",
            ]
        }
    )
    a = w.standardize_categories(labels, aliases={"Plstic": "Plastic"})
    assert a.category_match_method.iloc[0] == "ambiguous"
    assert a.waste_stream_standardized.iloc[1:3].tolist() == ["Dry", "Wet"]
    assert (
        a.waste_category_standardized.iloc[3] == "Plastic"
        and a.waste_subcategory_standardized.iloc[4] == "PET"
    )
    assert (
        w.standardize_categories(labels, rejected=["Plstic"]).category_match_method.iloc[3]
        == "rejected"
    )
    with pytest.raises(ConfigurationError):
        w.standardize_categories(labels, aliases={"x": "invalid"})


@pytest.mark.parametrize(
    "s,status",
    [
        ("31/02/2026", "invalid"),
        ("2024-02-29", "ok"),
        ("2026-02-29", "invalid"),
        ("2026/01/12", "ok"),
        ("12 January 2026", "ok"),
        ("12 Jan 2026", "ok"),
        ("04/05/2026", "ambiguous"),
        ("12.01.2026", "ambiguous"),
        ("2026-01-12T09:30:00", "ok"),
    ],
)
def test_date(s, status):
    assert w.parse_date(s)[1] == status


def test_dates_explicit():
    assert w.parse_date(60, excel_serial=True)[1] == "invalid"
    assert w.parse_date(61, excel_serial=True)[0] == "1900-03-01"
    assert w.parse_date("12/01/2026", False)[0] == "2026-12-01"
    assert w.parse_date("09:05", time_only=True)[0] == "09:05:00"
    assert w.parse_date("2026-05-01T02:00:00", timezone="Asia/Kolkata")[0].endswith("+05:30")
    assert w.parse_date("2026-11-01T01:30:00", timezone="America/New_York")[1] == "ambiguous"


@pytest.mark.parametrize(
    "bad",
    [
        {"unknown": True},
        {"quality": {"weights": dict.fromkeys(WEIGHTS, 0)}},
        {"quality": {"weights": {"validity": -1}}},
        {"anomaly": {"methods": ["magic"]}},
        {"anomaly": {"minimum": 50, "maximum": 10}},
        {"columns": {"fuzzy_review_threshold": 98}},
        {"missing": {"strategy": "magic"}},
        {"geo": {"boundary": "does-not-exist"}},
        {"units": {"allow_density_conversion": True}},
        {"general": {"decimal": ","}},
        {"dates": {"timezone": "Imaginary/Place"}},
        {"anomaly": {"contamination": 0.75}},
        {"duplicates": {"mode": "key"}},
        {"duplicates": {"mode": "near"}},
        {"anomaly": {"max_samples": -1}},
        {"decisions": [{"action": "unapproved"}]},
    ],
)
def test_settings(bad):
    with pytest.raises(ConfigurationError):
        w.Config.resolve(bad)


def test_score_and_nulls():
    for d in [
        pd.DataFrame(),
        pd.DataFrame(columns=["waste_quantity"]),
        pd.DataFrame({"test": ["Not applicable"]}),
    ]:
        assert w.clean(d).quality_score is None
    assert w.clean(pd.DataFrame({"x": [None]})).quality_score == 0
    r = w.clean(
        pd.DataFrame(
            {
                "x": [
                    0,
                    "0",
                    "Not applicable",
                    None,
                    "Unknown",
                    "Not collected",
                    "Below measurement limit",
                ]
            }
        )
    )
    assert r.quality_after["counts"]["completeness"] == (2, 6)
    assert r.quality_before["observed_completeness"] == r.quality_after["observed_completeness"]
    score, weights, coverage = weighted({"completeness": 60, "validity": 80})
    assert (
        score == pytest.approx((60 * 0.25 + 80 * 0.2) / 0.45)
        and coverage == 45
        and "geospatial_validity" not in weights
    )
    assert w.sensitivity(r.quality_after, draws=8, seed=8) == w.sensitivity(
        r.quality_after, draws=8, seed=8
    )
    assert (
        len(ranking_stability({"a": r.quality_after, "b": r.quality_after}, draws=10).columns) == 2
    )
    with pytest.raises(ConfigurationError):
        parse_yaml("a: &a [1]\nb: *a")
    with pytest.raises(ConfigurationError):
        parse_yaml("!!python/object:input {}")
    with pytest.raises(ConfigurationError):
        parse_yaml("[]")
