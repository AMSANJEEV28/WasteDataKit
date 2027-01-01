# Unit conversion

`wdk.convert_value` multiplies by the source factor and divides by the target factor within a dimension. The table gives the factor to the base unit. Unit aliases are case-folded. A local, finite conversion dictionary keeps the accepted vocabulary auditable.

| Base | Unit | Factor | Accepted names |
| --- | --- | --- | --- |
| kg | kg | 1 | kg, kgs, kilogram, kilograms, kilo, kilos |
| kg | g | 0.001 | g, gm, gms, gram, grams |
| kg | mg | 1e-06 | mg, milligram, milligrams |
| kg | quintal | 100 | q, quintal, quintals |
| kg | tonne | 1000 | tonne, tonnes, metric ton, metric tons, metric tonne, mt |
| kg | lb | 0.45359237 | lb, lbs, pound, pounds |
| kg | oz | 0.028349523125 | oz, ounce, ounces |
| liter | liter | 1 | l, litre, liter, litres, liters |
| liter | ml | 0.001 | ml, millilitre, milliliter, millilitres, milliliters, cc, cm3, cm³, cubic centimetre |
| liter | kl | 1000 | kl, kilolitre, kiloliter, m3, m³, cubic metre, cubic meter |
| km | km | 1 | km, kilometre, kilometer, kilometres, kilometers |
| km | m | 0.001 | m, metre, meter, metres, meters |
| km2 | km2 | 1 | km2, km², square kilometre, sq km |
| km2 | m2 | 1e-06 | m2, m², square metre, sq m |
| km2 | ha | 0.01 | hectare, hectares, ha |
| km2 | acre | 0.0040468564224 | acres, acre |
| min | min | 1 | min, minute, minutes |
| min | s | 0.016666666666666666 | s, second, seconds |
| min | h | 60 | h, hr, hour, hours |
| min | day | 1440 | day, days |
| kwh | kwh | 1 | kwh |
| kwh | wh | 0.001 | wh |

## Conflicting declarations

Generic quantities use the explicit field, inline label or detected header. Competing factors default to `conflict`. Select `units.conflict_action` as field, inline or header only when a data owner confirms precedence. A sole named waste mass in kg with a conflicting unit field receives a review flag. A project default applies only when explicitly supplied. Declare `ton` as metric, short or long, and `gallon` as US or imperial if applicable.

The pipeline writes `quantity_kg` for comparable mass and `quantity_l` for volume, with original measurement fields and a status. Kilograms carry no collection or generation assumption. Preserve ranges as unresolved. Estimates and uncertain values require separate review.

The optional `units.allowed_source_units` list restricts accepted source units for a generic quantity. An empty list permits all recognised units. For example, `[kg, g]` accepts gram and kilogram aliases. A listed unit must be unambiguous. A conflicting unit keeps its original input, produces no derived mass and is flagged by WDK-007. A compound input such as `1 kg 250 g` remains unresolved under WDK-009. The policy cannot detect an erroneous value that uses an allowed label.

## Optional retrospective unit review

In Cleaning Studio expand Reporting calendar and source unit checks. Choose the fields under Compare unit scales within. In YAML, `units.scale_group_by` is an empty list by default. A non-empty list enables the review. Select a single comparable observation grain, geography, measurement basis, period length and material. Multiple records of the same event can distort support. Resolve duplicates first.

For each positive, directly converted mass x, the reference m is the median of all other eligible masses with identical grouping fields. The result reports `scale_reference_n`, `scale_median_kg`, `scale_ratio` and `scale_status`. Review when x/m lies in [F/T, F×T] or [1/(F×T), T/F]. F is the configured factor and T is its multiplicative tolerance. Defaults are F = 1000, T = 2 and eight other observations. At least two peers are required, with 1 ≤ T < F. The method withholds assessments for missing groups, inadequate support, unrepresentable ratios, estimates and nonpositive or unusable quantities.

The formula suggests a scale discrepancy. It does not identify the correct label. It can miss systematic errors affecting a whole group and flag genuine exceptional events. It uses past and future peers for retrospective review. Keep these fields out of predictive models. The pipeline prohibits this option with forecasting imputation. Review Centre displays `UNIT-SCALE` findings separately from the 75 domain checks. WDQS is unchanged by this advisory step.

```yaml
units:
  scale_group_by: [village_name, waste_category_standardized]
  scale_minimum_peers: 8
  scale_factor: 1000
  scale_tolerance: 2
```

## Short histories and repeated events

Read the [worked example and paired evaluation](short-history.md) before opting in. Declare `units.scale_event_keys` to count each distinct source event once per group. Set `units.scale_sparse_minimum_peers` to a lower minimum of at least four for a stability check. Both options are off by default.

```yaml
general:
  name: Fictional collection slips
  observation_grain: trip_category
units:
  scale_group_by: [village_name, waste_category_standardized]
  scale_event_keys: [trip_id]
  scale_minimum_peers: 8
  scale_sparse_minimum_peers: 4
  scale_factor: 1000
  scale_tolerance: 2
```

## Density and counts

If instruments have documented units and dates, see [dated weighing records](instruments.md). If the evidence comes from other trips, see [short collection histories](short-history.md).

An explicit conversion can use `allow_density_conversion: true` with a positive `density` in kg/L or a `material_density_kg_per_l` column. Supply `density_source`. Estimated mass is volume in litres times density. The optional absolute density uncertainty propagates as absolute litres times uncertainty, assuming fixed volume. A configured `factors_kg` entry such as a measured kg per container is an estimate. The operator must verify the applicability and source of any factor.
