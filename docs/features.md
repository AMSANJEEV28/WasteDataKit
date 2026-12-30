# Feature engineering

Pass canonical data with one observation grain to `wdk.engineer`. It returns a new frame and a dictionary including formula, source requirements and skip reasons. A missing input, non-positive denominator, invalid period or existing output name can withhold a result. Use `features.rename` to resolve naming conflicts. Never combine unlike currencies or sum overlapping recovery stages.

## Ratios

| Feature | Formula | Unit |
| --- | --- | --- |
| per_capita_daily_generation | 1 × waste_generated_kg / (population × reporting_days) | kg/person/day |
| collected_per_household | 1 × waste_collected_kg / (households_served) | kg/served household |
| collection_coverage | 100 × households_served / (household_count) | % |
| segregation_participation | 100 × households_segregating / (eligible_households) | % |
| generation_density | 1 × waste_generated_kg / (area_sq_km) | kg/km²/period |
| collected_per_trip | 1 × waste_collected_kg / (number_of_trips) | kg/trip |
| collected_per_worker_hour | 1 × waste_collected_kg / (number_of_workers × operating_hours) | kg/worker-hour |
| collected_per_km | 1 × waste_collected_kg / (distance_travelled_km) | kg/km |
| vehicle_utilisation | 100 × vehicle_load_kg / (vehicle_capacity_kg) | % |
| cost_per_kg | 1 × collection_cost / (waste_collected_kg) | currency/kg |
| cost_per_household | 1 × collection_cost / (households_served) | currency/household |
| km_per_household | 1 × distance_travelled_km / (households_served) | km/household |
| fuel_per_km | 1 × fuel_consumption_l / (distance_travelled_km) | L/km |
| energy_per_kg | 1 × electricity_consumption_kwh / (waste_processed_kg) | kWh/kg |
| minutes_per_household | 1 × collection_duration_min / (households_served) | min/household |
| households_per_worker | 1 × households_served / (number_of_workers) | households/worker |
| revenue_per_kg | 1 × user_fee_collected / (waste_collected_kg) | currency/kg |
| household_density | 1 × household_count / (area_sq_km) | households/km² |
| population_density | 1 × population / (area_sq_km) | people/km² |
| built_up_density | 100 × built_up_area_sq_km / (area_sq_km) | % |
| recycling_rate | 100 × waste_recycled_kg / (input_kg) | % |
| recovery_rate | 100 × waste_recovered_kg / (input_kg) | % |
| rejection_rate | 100 × waste_rejected_kg / (input_kg) | % |
| diversion_rate | 100 × diverted_kg / (input_kg) | % |
| organic_fraction | 100 × organic_waste_kg / (total_mass_kg) | % |
| paper_fraction | 100 × paper_waste_kg / (total_mass_kg) | % |
| plastic_fraction | 100 × plastic_waste_kg / (total_mass_kg) | % |
| glass_fraction | 100 × glass_waste_kg / (total_mass_kg) | % |
| metal_fraction | 100 × metal_waste_kg / (total_mass_kg) | % |
| residual_fraction | 100 × residual_waste_kg / (total_mass_kg) | % |

For utilisation outside a single-trip grain, capacity is multiplied by trip count. Use a currency field for financial indicators. Use `features.denominators` to replace a single mass denominator with a comparable kg column. Make sure all numerators and denominators refer to the same scope.

## Calendar and series

`reporting_days` is inclusive end minus start plus one, or an explicit duration. `year`, `month`, `quarter`, `day`, `weekday` (Monday is zero), `weekend`, `iso_week` and `season` use UTC. Supply a month mapping for seasons and an explicit `accessibility` dictionary for `accessibility_category`.

The ordered series shifts by one before computing `lag`, `rolling_mean`, `rolling_std`, `previous_change` and `percent_change`. A change on row t compares the previous two observations. Set `series`, `time_column`, `group_by` and `window`. Repeated or missing group times require review. Use spatial helpers for distance and OPZ totals.
