# Canonical dataset schema

Each source may supply a subset. Recognised columns have a role for parsing, grouping, checking or reporting. Unmapped fields remain available. Keep IDs as text. The generated `wdk_row_id` is separate from the source. Quantity suffixes such as `_kg`, `_l`, `_km` and `_min` declare dimensions. A generic quantity requires a unit, and its accounting basis must be supplied independently.

## Identifiers

`record_id`, `source_id`, `trip_id`, `batch_id`, `survey_id`, `household_id`, `facility_id`, `vehicle_id`, `worker_id`, `ward_number`, `zone_id`, `opz_id`, `administrative_code`

## Administration

`country`, `state`, `district`, `subdistrict`, `block`, `gram_panchayat`, `village_name`, `ward_name`, `locality`, `settlement_type`

## Spatial

`geometry`, `crs`

## Dates

`observation_date`, `collection_date`, `collection_time`, `collection_start`, `collection_end`, `reporting_period_start`, `reporting_period_end`, `survey_date`

## Descriptors

`reporting_frequency`, `timezone`, `waste_category`, `waste_subcategory`, `material_type`, `quantity_unit`, `waste_source`, `measurement_method`, `measurement_basis`, `waste_stream`, `physical_state`, `handling_classification`, `recyclability_status`, `contamination_status`, `segregation_status`, `collection_frequency`, `collection_status`, `collection_method`, `vehicle_type`, `facility_type`, `currency`, `data_source`, `observation_method`, `estimated_value`, `verification_status`, `remarks`, `original_category`, `original_quantity`, `original_unit`, `quality_flags`, `review_status`, `observation_grain`, `reporting_id`, `revenue_currency`

## Numeric

`latitude`, `longitude`, `elevation_m`, `area_sq_km`, `built_up_area_sq_km`, `road_width_m`, `accessibility_score`, `distance_to_mrf_km`, `distance_to_collection_point_km`, `slope_percent`, `waste_quantity`, `waste_generated_kg`, `waste_collected_kg`, `waste_recycled_kg`, `waste_processed_kg`, `waste_disposed_kg`, `waste_rejected_kg`, `organic_waste_kg`, `plastic_waste_kg`, `paper_waste_kg`, `glass_waste_kg`, `metal_waste_kg`, `textile_waste_kg`, `e_waste_kg`, `sanitary_waste_kg`, `hazardous_waste_kg`, `mixed_waste_kg`, `other_waste_kg`, `residual_waste_kg`, `waste_volume_l`, `material_density_kg_per_l`, `population`, `household_count`, `households_registered`, `households_served`, `households_missed`, `households_segregating`, `commercial_establishments`, `institutional_establishments`, `collection_duration_min`, `vehicle_capacity_kg`, `vehicle_load_kg`, `distance_travelled_km`, `number_of_trips`, `number_of_workers`, `fuel_consumption_l`, `electricity_consumption_kwh`, `operating_hours`, `collection_cost`, `transportation_cost`, `processing_cost`, `labour_cost`, `fuel_cost`, `maintenance_cost`, `total_cost`, `recycling_revenue`, `user_fee_collected`, `price_per_kg`, `measurement_uncertainty`, `input_kg`, `opening_stock_kg`, `closing_stock_kg`, `output_kg`, `losses_kg`, `waste_recovered_kg`, `diverted_kg`, `total_mass_kg`, `trip_load_sum_kg`, `coverage_percent`, `eligible_households`, `reporting_days`

## Built-in aliases

Use a project alias list for local forms after checking their semantics.

| Canonical field | Examples |
| --- | --- |
| record_id | record no, record number |
| village_name | village, settlement, village name, name of village, gaon, gram, habitation name |
| gram_panchayat | gp, panchayat, gram panchayat name |
| ward_number | ward no |
| waste_category | waste type, category, material category, type of waste, waste class |
| waste_quantity | weight, quantity, waste qty, waste weight, qty, total weight, waste mass |
| quantity_unit | unit, units, weight unit, uom |
| waste_collected_kg | waste collected kg, collected quantity kg, garbage collected kg, collected waste kg |
| waste_generated_kg | generation kg, waste generation kg, generated waste kg |
| latitude | lat, gps latitude, gps lat, latitude decimal |
| longitude | lng, long, lon, gps long, gps longitude, gps lon |
| collection_date | date of collection, pickup date, collection day |
| household_count | no of households, households, total households, total hh, hh count |
| households_served | total hh covered, households covered, hh served |
| distance_to_mrf_km | mrf distance km, distance from mrf km |
| opz_id | opz, operational planning zone |
| vehicle_id | vehicle number, vehicle no |
| trip_id | trip number, trip no |
| population | total population, inhabitants |
