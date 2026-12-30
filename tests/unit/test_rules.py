"""Every catalogue entry gets an actual failing observation and an absence check."""

import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import ConfigurationError
from wastedatakit.validation import CATALOG, Rule, RuleResult, evaluate


@pytest.fixture(scope="module")
def failing_checks():
    r = dict(
        waste_collected_kg=-1,
        waste_generated_kg=-1,
        waste_recycled_kg=-1,
        waste_disposed_kg=-1,
        waste_category="Plastic",
        waste_subcategory="Leaves",
        material_type="???",
        waste_stream="Wet",
        population=-5,
        household_count=-1.5,
        households_served=10,
        households_registered=3,
        households_segregating=10,
        eligible_households=5,
        households_missed=4,
        coverage_percent=120,
        collection_date="2026-05-01",
        collection_duration_min=-1,
        reporting_period_start="2026-06-01",
        reporting_period_end="2026-05-31",
        collection_start="23:50",
        collection_end="02:00",
        vehicle_load_kg=300,
        vehicle_capacity_kg=200,
        distance_travelled_km=-10,
        fuel_consumption_l=-2,
        number_of_trips=1,
        number_of_workers=-1,
        collection_status="failed",
        trip_load_sum_kg=280,
        plastic_percent=110,
        metal_percent=20,
        total_mass_kg=5,
        metal_waste_kg=7,
        input_kg=1,
        opening_stock_kg=0,
        closing_stock_kg=0,
        output_kg=4,
        losses_kg=1,
        batch_id="b",
        collection_cost=-1,
        total_cost=50,
        currency="INR",
        revenue_currency="USD",
        price_per_kg=5,
        recycling_revenue=0,
        latitude=130,
        longitude=35,
        distance_to_mrf_km=-1,
        record_id="X",
        trip_id="T",
        waste_quantity=5,
        quantity_unit="kg",
        village_name="Fiction",
        gram_panchayat="Test",
        observation_grain="monthly",
        reporting_id="A",
    )
    d = pd.DataFrame(
        [
            r,
            r,
            dict(r, waste_quantity=0),
            dict(
                r,
                waste_quantity=5,
                quantity_unit=None,
                waste_category="plstic",
                population=100,
                household_count=1,
                collection_date="2026-05-05",
                vehicle_capacity_kg=0,
                waste_collected_kg=2,
                collection_duration_min=0,
                revenue_currency="INR",
                waste_recycled_kg=5,
                latitude=0,
                longitude=0,
            ),
            dict(
                r,
                waste_quantity="15",
                quantity_unit="bags",
                waste_category="??",
                population=0,
                collection_date="02/03/2026",
                number_of_trips=1.5,
                currency=None,
                latitude=None,
                longitude=185,
            ),
            dict(
                r,
                waste_quantity="5 km",
                quantity_unit="km",
                collection_date="2026-02-31",
                collection_duration_min=5,
                distance_travelled_km=90,
            ),
            dict(r, waste_quantity="inf"),
            dict(r, waste_quantity="5-7 kg"),
        ]
    )
    opts = dict(
        general={"observation_grain": "vehicle_trip"},
        dates={"reference_date": "2026-01-01", "interval_days": 1, "group_by": ["reporting_id"]},
        duplicates={"keys": ["record_id"]},
        validation={
            "stream_materials": {"Wet": ["Organic"]},
            "zero_review": True,
            "exclusive_households": True,
            "max_people_per_household": 10,
            "reporting_key": ["reporting_id", "collection_date"],
            "max_speed": 50,
            "composition": ["plastic_percent", "metal_percent"],
            "masses": ["metal_waste_kg"],
            "matched_balance": True,
            "costs": ["collection_cost"],
            "matched_revenue": True,
            "required": ["survey_id"],
            "admin_parents": {"Fiction": "Other"},
            "require_basis": True,
        },
    )
    checks = w.validate(d, **opts)
    found = set(checks.issues.rule_id)
    # Range and swap tests require a declared angular CRS. Keep the unknown-CRS fixture too.
    angular = w.validate(d, geo={"source_crs": "EPSG:4326"}, **opts)
    found.update(angular.issues.rule_id)
    assert not checks.rules.status.eq("evaluation error").any()
    from shapely.geometry import Polygon

    geo = pd.DataFrame(
        {
            "geometry": [Polygon([(0, 0), (0, 1), (1, 0), (1, 1)]), Polygon()],
            "boundary_status": ["outside", "inside"],
            "zone_status": ["conflict", "assigned"],
        }
    )
    found.update(evaluate(geo, w.Config()).issues.rule_id)
    conflict = w.validate(pd.DataFrame({"village": ["a"], "gaon": ["b"]}))
    found.update(conflict.issues.rule_id)
    return found


@pytest.mark.parametrize("rule_id", [r["rule_id"] for r in CATALOG])
def test_registered_rule_detects_and_abstains(rule_id, failing_checks):
    assert rule_id in failing_checks
    absent = evaluate(pd.DataFrame({"unrelated": ["x"]}), w.Config()).explain(rule_id)
    assert absent["status"] == "skipped" and absent["evaluated"] == 0


def test_grain_inventory_and_oversight():
    d = pd.DataFrame(
        dict(
            vehicle_capacity_kg=[100],
            vehicle_load_kg=[180],
            number_of_trips=[2],
            input_kg=[20],
            opening_stock_kg=[30],
            waste_recycled_kg=[45],
            households_registered=[1],
            households_served=[2],
        )
    )
    result = w.validate(d, validation={"matched_balance": True})
    assert result.explain("WDK-035")["status"] == "passed"
    assert result.explain("WDK-047")["status"] == "passed"
    assert result.explain("WDK-019")["severity"] == "warning"
    assert w.validate(d).explain("WDK-047")["status"] == "skipped"
    assert (
        w.validate(d, general={"observation_grain": "vehicle_trip"}).explain("WDK-035")["failed"]
        == 1
    )


def test_custom():
    class Limit(Rule):
        rule_id = "MINE"
        required_columns = ["population"]

        def evaluate(self, data):
            return RuleResult.from_mask(data.population > 100, "Check sample")

    class Invalid(Rule):
        rule_id = "BROKEN"

        def evaluate(self, data):
            raise ArithmeticError("Bad input")

    r = w.validate(pd.DataFrame({"population": [10, 101]}), rules=[Limit(), Invalid()])
    assert r.explain("MINE")["failed"] == 1
    assert r.explain("BROKEN")["status"] == "evaluation error"
    with pytest.raises(ConfigurationError):
        w.validate(pd.DataFrame({"population": [10]}), rules=[Limit(), Limit()])
