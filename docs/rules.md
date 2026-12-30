# Validation rule reference

The catalogue is ordered by the built-in rule IDs. Prerequisites include policy declarations where necessary. Unit and grain descriptions refer to comparable observations. Review the actual evaluated count and skip reason for your run. Each individual check can contribute to its stated dimension only when the denominator is positive.

## Measurement

### WDK-001 · Negative collected waste

**Error** · validity · version 0.1.0

Required inputs include `waste_collected_kg`. Scope covers any row with comparable fields. Unit context is kg.

Negative collection total in kg. A reversal may require a separate accounting record.

Check source notation, dimensional unit and sign before editing.

### WDK-002 · Negative generated waste

**Error** · validity · version 0.1.0

Required inputs include `waste_generated_kg`. Scope covers any row with comparable fields. Unit context is kg.

Negative generation total in kg. Verify the sign and reference period.

Check source notation, dimensional unit and sign before editing.

### WDK-003 · Negative recycled waste

**Error** · validity · version 0.1.0

Required inputs include `waste_recycled_kg`. Scope covers any row with comparable fields. Unit context is kg.

Recycled output below zero kg. Verify returns and adjustments.

Check source notation, dimensional unit and sign before editing.

### WDK-004 · Negative disposed waste

**Error** · validity · version 0.1.0

Required inputs include `waste_disposed_kg`. Scope covers any row with comparable fields. Unit context is kg.

Disposal quantity below zero kg. Check the receiving facility log.

Check source notation, dimensional unit and sign before editing.

### WDK-005 · Missing unit for a quantity

**Error** · validity · version 0.1.0

Required inputs include `unit_status`. Scope covers any row with comparable fields. Unit context is field-specific.

A parseable quantity has no inline, header, field or explicitly declared default unit.

Check source notation, dimensional unit and sign before editing.

### WDK-006 · Unsupported unit

**Error** · validity · version 0.1.0

Required inputs include `unit_status`. Scope covers any row with comparable fields. Unit context is field-specific.

The stated unit is outside the table of known or declared regional units.

Check source notation, dimensional unit and sign before editing.

### WDK-007 · Incompatible or conflicting units

**Error** · validity · version 0.1.1

Required inputs include `unit_status`. Scope covers any row with comparable fields. Unit context is field-specific.

A known dimension is incompatible or stated units disagree with each other or with the allowed source units.

Check source notation, dimensional unit and sign before editing.

### WDK-008 · Non-finite measurement

**Critical** · validity · version 0.1.0

Required inputs include `numeric fields`. Scope covers any row with comparable fields. Unit context is field-specific.

A recognised numerical column contains infinity or a value beyond floating-point range.

Check source notation, dimensional unit and sign before editing.

### WDK-009 · Invalid number or waste quantity

**Error** · validity · version 0.1.1

Required inputs include `numeric fields`. Scope covers any row with comparable fields. Unit context is field-specific.

Invalid notation, compound reading, unresolved approximation or interval, fractional demographic counts or negative generic/component waste. A declared daily limit also applies when duration is available.

Check source notation, dimensional unit and sign before editing.

### WDK-010 · Zero requires contextual review

**Warning** · validity · version 0.1.0

Required inputs include `numeric fields`. Scope covers any row with comparable fields. Unit context is field-specific.

A zero quantity is flagged only if validation.zero_review is enabled. Real zeroes can be correct.

Check source notation, dimensional unit and sign before editing.

## Classification

### WDK-011 · Unknown waste category

**Warning** · validity · version 0.1.0

Required inputs include `category_match_method`. Scope covers any row with comparable fields. Unit context is field-specific.

The material dictionary has no resolution or the proposed mapping was rejected.

Check the raw description against the taxonomy and confirm the material or stream.

### WDK-012 · Unresolved category suggestion

**Warning** · validity · version 0.1.0

Required inputs include `category_match_method`. Scope covers any row with comparable fields. Unit context is field-specific.

A fuzzy, phrase or multi-material match needs a decision. No proposed label is applied.

Check the raw description against the taxonomy and confirm the material or stream.

### WDK-013 · Category and subcategory disagree

**Error** · consistency · version 0.1.0

Required inputs include `waste_category_standardized waste_subcategory`. Scope covers any row with comparable fields. Unit context is field-specific.

The supplied subcategory is absent from the identified parent's child list.

Check the raw description against the taxonomy and confirm the material or stream.

### WDK-014 · Unrecognised material description

**Warning** · validity · version 0.1.0

Required inputs include `material_type`. Scope covers any row with comparable fields. Unit context is field-specific.

The material description itself requires review under the active taxonomy.

Check the raw description against the taxonomy and confirm the material or stream.

### WDK-015 · Stream and classification disagree

**Error** · consistency · version 0.1.0

Required inputs include `waste_stream waste_category_standardized`. Scope covers any row with comparable fields. Unit context is field-specific.

A material falls outside the locally declared validation.stream_materials list for its stream.

Check the raw description against the taxonomy and confirm the material or stream.

## Households

### WDK-016 · Negative population

**Error** · validity · version 0.1.0

Required inputs include `population`. Scope covers any row with comparable fields. Unit context is field-specific.

Population below zero persons.

Confirm eligible households, registration and period boundaries.

### WDK-017 · Negative household count

**Error** · validity · version 0.1.0

Required inputs include `household fields`. Scope covers any row with comparable fields. Unit context is field-specific.

Any household count below zero households.

Confirm eligible households, registration and period boundaries.

### WDK-018 · Fractional household count

**Error** · validity · version 0.1.0

Required inputs include `household fields`. Scope covers any row with comparable fields. Unit context is field-specific.

Nonintegral household counts. Survey-weighted estimates may be fractional.

Confirm eligible households, registration and period boundaries.

### WDK-019 · Served exceeds registered

**Warning** · consistency · version 0.1.0

Required inputs include `households_served households_registered`. Scope covers any row with comparable fields. Unit context is field-specific.

Served households exceed registered households. Service may include unregistered users.

Confirm eligible households, registration and period boundaries.

### WDK-020 · Segregating exceeds eligible

**Warning** · consistency · version 0.1.0

Required inputs include `households_segregating eligible_households`. Scope covers any row with comparable fields. Unit context is field-specific.

Segregating households exceed eligible_households or the declared household_count fallback.

Confirm eligible households, registration and period boundaries.

### WDK-021 · Missed exceeds household count

**Warning** · consistency · version 0.1.0

Required inputs include `households_missed household_count`. Scope covers any row with comparable fields. Unit context is field-specific.

Missed households exceed the household count.

Confirm eligible households, registration and period boundaries.

### WDK-022 · Coverage outside 0–100 percent

**Error** · validity · version 0.1.0

Required inputs include `coverage_percent`. Scope covers any row with comparable fields. Unit context is percentage points.

Coverage is outside 0–100 percent or the served count lies outside the total if coverage is absent.

Confirm eligible households, registration and period boundaries.

### WDK-023 · Served and missed do not sum to total

**Warning** · consistency · version 0.1.0

Required inputs include `households_served households_missed household_count`. Scope covers any row with comparable fields. Unit context is field-specific.

Served plus missed differs from household_count only when validation.exclusive_households is true.

Confirm eligible households, registration and period boundaries.

### WDK-024 · Invalid or missing per-capita denominator

**Error** · consistency · version 0.1.0

Required inputs include `waste_generated_kg population`. Scope covers any row with comparable fields. Unit context is field-specific.

Generated mass is observed and the supplied population field is missing or nonpositive.

Confirm eligible households, registration and period boundaries.

### WDK-025 · Unusual persons per household

**Warning** · consistency · version 0.1.0

Required inputs include `population household_count`. Scope covers any row with comparable fields. Unit context is field-specific.

Population exceeds household_count times validation.max_people_per_household.

Confirm eligible households, registration and period boundaries.

## Time

### WDK-026 · Invalid date or time

**Error** · validity · version 0.1.0

Required inputs include `date fields`. Scope covers any row with comparable fields. Unit context is field-specific.

An observed date, timestamp or clock time cannot be parsed under the declared convention.

Check the source calendar, shift, timezone and reporting schedule.

### WDK-027 · Ambiguous date

**Warning** · validity · version 0.1.0

Required inputs include `date fields`. Scope covers any row with comparable fields. Unit context is field-specific.

Both calendar orders are viable or the declared local timezone has a clock transition.

Check the source calendar, shift, timezone and reporting schedule.

### WDK-028 · Future observation

**Warning** · consistency · version 0.1.0

Required inputs include `date fields`. Scope covers any row with comparable fields. Unit context is field-specific.

An observation follows dates.reference_date, compared by the local ISO calendar date.

Check the source calendar, shift, timezone and reporting schedule.

### WDK-029 · Negative collection duration

**Error** · validity · version 0.1.0

Required inputs include `collection_duration_min`. Scope covers any row with comparable fields. Unit context is minutes.

Recorded collection duration is negative in minutes.

Check the source calendar, shift, timezone and reporting schedule.

### WDK-030 · Invalid reporting period

**Error** · consistency · version 0.1.1

Required inputs include `reporting_period_start and reporting_period_end or a declared period label`. Scope covers any row with comparable fields. Unit context is field-specific.

The period label is invalid, the end precedes the start or time awareness differs.

Check the source calendar, shift, timezone and reporting schedule.

### WDK-031 · Irregular or missing reporting interval

**Warning** · consistency · version 0.1.1

Required inputs include `collection_date or a declared period label`. Scope covers any row with comparable fields. Unit context is field-specific.

A gap differs from dates.interval_days after sorting within dates.group_by. Repeated times give zero gap. A configured calendar can instead compare successive month, quarter or year labels.

Check the source calendar, shift, timezone and reporting schedule.

### WDK-032 · Repeated reporting key and period

**Warning** · consistency · version 0.1.0

Required inputs include `declared reporting key`. Scope covers any row with comparable fields. Unit context is field-specific.

A complete validation.reporting_key tuple occurs more than once. Include period fields in the key.

Check the source calendar, shift, timezone and reporting schedule.

### WDK-033 · Collection end before start or timezone mismatch

**Warning** · consistency · version 0.1.0

Required inputs include `collection_start collection_end`. Scope covers any row with comparable fields. Unit context is field-specific.

The collection end precedes its start or timezone awareness differs. Confirm possible overnight shifts.

Check the source calendar, shift, timezone and reporting schedule.

## Operations

### WDK-034 · Negative travel distance

**Error** · validity · version 0.1.0

Required inputs include `distance_travelled_km`. Scope covers any row with comparable fields. Unit context is km.

Negative reported travel distance in km.

Verify trip grain, logs and declared vehicle limits.

### WDK-035 · Load exceeds applicable capacity

**Warning** · consistency · version 0.1.0

Required inputs include `vehicle_load_kg vehicle_capacity_kg`. Scope covers trip or capacity-adjusted total. Unit context is kg.

For a vehicle trip use one capacity. Otherwise compare load with capacity times the positive integral trip count.

Verify trip grain, logs and declared vehicle limits.

### WDK-036 · Non-positive vehicle capacity

**Error** · validity · version 0.1.0

Required inputs include `vehicle_capacity_kg`. Scope covers any row with comparable fields. Unit context is kg.

Vehicle capacity is zero or negative in kg.

Verify trip grain, logs and declared vehicle limits.

### WDK-037 · Negative fuel use

**Error** · validity · version 0.1.0

Required inputs include `fuel_consumption_l`. Scope covers any row with comparable fields. Unit context is field-specific.

Fuel consumption is negative in litres.

Verify trip grain, logs and declared vehicle limits.

### WDK-038 · Invalid trip count

**Error** · validity · version 0.1.0

Required inputs include `number_of_trips`. Scope covers any row with comparable fields. Unit context is field-specific.

Trip count is negative or nonintegral. Zero can represent an idle day.

Verify trip grain, logs and declared vehicle limits.

### WDK-039 · Negative worker count

**Error** · validity · version 0.1.0

Required inputs include `number_of_workers`. Scope covers any row with comparable fields. Unit context is field-specific.

The declared worker count is negative.

Verify trip grain, logs and declared vehicle limits.

### WDK-040 · Positive collection despite failure status

**Warning** · consistency · version 0.1.0

Required inputs include `waste_collected_kg collection_status`. Scope covers any row with comparable fields. Unit context is field-specific.

Positive kg collection paired with a declared failure, cancellation or explicit noncollection.

Verify trip grain, logs and declared vehicle limits.

### WDK-041 · Zero duration with positive collection

**Warning** · consistency · version 0.1.0

Required inputs include `collection_duration_min waste_collected_kg`. Scope covers any row with comparable fields. Unit context is minutes.

Duration equals zero minutes despite positive collected mass.

Verify trip grain, logs and declared vehicle limits.

### WDK-042 · Travel speed above configured limit

**Warning** · consistency · version 0.1.0

Required inputs include `distance_travelled_km collection_duration_min`. Scope covers any row with comparable fields. Unit context is km/h.

Distance times 60 exceeds validation.max_speed times positive duration in minutes.

Verify trip grain, logs and declared vehicle limits.

### WDK-043 · Aggregated vehicle load and trip sum disagree

**Error** · consistency · version 0.1.0

Required inputs include `vehicle_load_kg trip_load_sum_kg`. Scope covers any row with comparable fields. Unit context is kg.

Absolute difference between vehicle_load_kg and trip_load_sum_kg exceeds the mass tolerance.

Verify trip grain, logs and declared vehicle limits.

## Material balance

### WDK-044 · Composition fraction outside 0–100 percent

**Error** · validity · version 0.1.0

Required inputs include `composition columns`. Scope covers any row with comparable fields. Unit context is percentage points.

An applicable composition percentage is outside 0–100 percentage points.

Reconcile matched batches, stock movements and losses in kg.

### WDK-045 · Complete composition does not total 100 percent

**Error** · consistency · version 0.1.0

Required inputs include `declared composition`. Scope covers any row with comparable fields. Unit context is percentage points.

The complete validation.composition list differs from 100 by more than the percentage tolerance.

Reconcile matched batches, stock movements and losses in kg.

### WDK-046 · Component mass sum differs from total

**Error** · consistency · version 0.1.0

Required inputs include `total_mass_kg declared masses`. Scope covers any row with comparable fields. Unit context is kg.

The complete validation.masses list differs from total_mass_kg beyond the mass tolerance.

Reconcile matched batches, stock movements and losses in kg.

### WDK-047 · Recycled mass exceeds available stock

**Error** · consistency · version 0.1.0

Required inputs include `waste_recycled_kg input_kg opening_stock_kg`. Scope covers matched material flow. Unit context is kg.

Recycled mass exceeds input plus opening inventory with tolerance. Enable validation.matched_balance.

Reconcile matched batches, stock movements and losses in kg.

### WDK-048 · Output exceeds net available input

**Error** · consistency · version 0.1.0

Required inputs include `output_kg input_kg opening_stock_kg closing_stock_kg`. Scope covers matched material flow. Unit context is kg.

Output exceeds input plus opening stock less closing stock with tolerance. Require matched boundaries.

Reconcile matched batches, stock movements and losses in kg.

### WDK-049 · Batch inputs and outputs do not balance

**Error** · consistency · version 0.1.0

Required inputs include `batch_id input_kg opening_stock_kg output_kg closing_stock_kg losses_kg`. Scope covers matched material flow. Unit context is kg.

A named batch has a residual above tolerance in absolute kg after output, closing stock and losses.

Reconcile matched batches, stock movements and losses in kg.

### WDK-050 · Unexplained mass balance residual

**Error** · consistency · version 0.1.0

Required inputs include `input_kg opening_stock_kg output_kg closing_stock_kg losses_kg`. Scope covers matched material flow. Unit context is kg.

The absolute residual input + opening stock − output − closing stock − losses exceeds the mass tolerance.

Reconcile matched batches, stock movements and losses in kg.

## Finance

### WDK-051 · Negative cost

**Warning** · validity · version 0.1.0

Required inputs include `cost columns`. Scope covers any row with comparable fields. Unit context is currency of record.

A reported cost is negative. Refunds or corrections may be valid.

Check period, currency and component coverage against source accounts.

### WDK-052 · Currency missing

**Error** · validity · version 0.1.0

Required inputs include `monetary fields`. Scope covers any row with comparable fields. Unit context is currency of record.

At least one cost, revenue, fee or price is present without a currency code.

Check period, currency and component coverage against source accounts.

### WDK-053 · Mismatched currency codes

**Error** · consistency · version 0.1.0

Required inputs include `currency revenue_currency`. Scope covers any row with comparable fields. Unit context is currency of record.

Declared operating and revenue currency codes differ.

Check period, currency and component coverage against source accounts.

### WDK-054 · Component costs differ from total

**Error** · consistency · version 0.1.0

Required inputs include `total_cost declared costs`. Scope covers any row with comparable fields. Unit context is currency of record.

The sum of the complete, declared cost components differs from total cost beyond cost_tolerance.

Check period, currency and component coverage against source accounts.

### WDK-055 · Revenue differs from matched sales

**Error** · consistency · version 0.1.0

Required inputs include `waste_recycled_kg price_per_kg recycling_revenue currency`. Scope covers any row with comparable fields. Unit context is currency of record.

Matched revenue differs from recycled quantity times sale price. Enable matched_revenue and use consistent currencies.

Check period, currency and component coverage against source accounts.

## Geography

### WDK-056 · Invalid latitude

**Error** · geospatial_validity · version 0.1.0

Required inputs include `latitude`. Scope covers any row with comparable fields. Unit context is degrees.

A named geographic latitude is nonnumeric or outside the closed interval from −90 to 90 degrees.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-057 · Invalid longitude

**Error** · geospatial_validity · version 0.1.0

Required inputs include `longitude`. Scope covers any row with comparable fields. Unit context is degrees.

A named geographic longitude is nonnumeric or outside the closed interval from −180 to 180 degrees.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-058 · Incomplete coordinate pair

**Warning** · geospatial_validity · version 0.1.0

Required inputs include `latitude longitude`. Scope covers any row with comparable fields. Unit context is field-specific.

Either coordinate is missing or cannot be parsed. A missing pair is retained.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-059 · Suspected swapped coordinates

**Warning** · geospatial_validity · version 0.1.0

Required inputs include `latitude longitude`. Scope covers any row with comparable fields. Unit context is degrees.

Absolute latitude exceeds 90 but is at most 180 and longitude fits latitude bounds. Inspect only.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-060 · Point outside study area

**Warning** · geospatial_validity · version 0.1.0

Required inputs include `boundary_status`. Scope covers any row with comparable fields. Unit context is field-specific.

Point lies outside the supplied valid study polygon and configured tolerance.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-061 · Unknown CRS

**Warning** · geospatial_validity · version 0.1.0

Required inputs include `spatial fields`. Scope covers any row with comparable fields. Unit context is field-specific.

No single source CRS is known. Range screening of named angular columns does not imply assignment of a CRS.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-062 · Invalid or unsupported geometry

**Error** · geospatial_validity · version 0.1.0

Required inputs include `geometry`. Scope covers any row with comparable fields. Unit context is field-specific.

Invalid geometry or type outside Point, LineString, Polygon and their multipart equivalents.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-063 · Empty geometry

**Error** · geospatial_validity · version 0.1.0

Required inputs include `geometry`. Scope covers any row with comparable fields. Unit context is field-specific.

Null or empty geometry. Retain the source for correction.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-064 · Inconsistent or ambiguous OPZ

**Warning** · geospatial_validity · version 0.1.0

Required inputs include `zone_status`. Scope covers any row with comparable fields. Unit context is field-specific.

A point has no matching zone, more than one match or a conflicting declared OPZ.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-065 · Repeated spatial point

**Warning** · geospatial_validity · version 0.1.0

Required inputs include `latitude longitude`. Scope covers any row with comparable fields. Unit context is field-specific.

A complete coordinate pair occurs more than once. Multi-visit sites can be valid.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-066 · Zero-zero location

**Warning** · geospatial_validity · version 0.1.0

Required inputs include `latitude longitude`. Scope covers any row with comparable fields. Unit context is field-specific.

Both coordinates equal zero. Confirm the study extent.

Verify CRS, boundaries and source geometry. Retain the original location.

### WDK-067 · Negative facility distance

**Error** · geospatial_validity · version 0.1.0

Required inputs include `distance_to_mrf_km`. Scope covers any row with comparable fields. Unit context is km.

Reported distance to the material recovery facility is below zero km.

Verify CRS, boundaries and source geometry. Retain the original location.

## Integrity

### WDK-068 · Duplicate declared identifier

**Error** · duplicates · version 0.1.0

Required inputs include `declared unique key`. Scope covers any row with comparable fields. Unit context is field-specific.

A complete duplicates.keys tuple declared unique occurs more than once.

Review source keys, mapping and observation grain before resolving.

### WDK-069 · Exact duplicate

**Warning** · duplicates · version 0.1.0

Required inputs include `source fields`. Scope covers any row with comparable fields. Unit context is field-specific.

An exact comparison group repeats across selected columns. No default deletion.

Review source keys, mapping and observation grain before resolving.

### WDK-070 · Potential semantic duplicate

**Warning** · duplicates · version 0.1.0

Required inputs include `standardised fields`. Scope covers any row with comparable fields. Unit context is field-specific.

Comparable records share a normalised contextual key and equivalent mass, or meet blocked near-match criteria.

Review source keys, mapping and observation grain before resolving.

### WDK-071 · Missing required field

**Error** · validity · version 0.1.0

Required inputs include `declared fields`. Scope covers any row with comparable fields. Unit context is field-specific.

A validation.required field is absent or its value is empty on a row.

Review source keys, mapping and observation grain before resolving.

### WDK-072 · Column mapping conflict

**Critical** · validity · version 0.1.0

Required inputs include `source headers`. Scope covers any row with comparable fields. Unit context is field-specific.

Competing source mappings remain unresolved or explicit coalescing found disagreeing non-null values.

Review source keys, mapping and observation grain before resolving.

### WDK-073 · Conflicting administrative hierarchy

**Warning** · consistency · version 0.1.0

Required inputs include `village_name gram_panchayat`. Scope covers any row with comparable fields. Unit context is field-specific.

A village conflicts with the current validation.admin_parents lookup. Check similarly named settlements.

Review source keys, mapping and observation grain before resolving.

### WDK-074 · Unresolved measurement basis

**Warning** · consistency · version 0.1.0

Required inputs include `waste_quantity measurement_basis`. Scope covers any row with comparable fields. Unit context is field-specific.

A generic quantity lacks a measurement basis and validation.require_basis is enabled.

Review source keys, mapping and observation grain before resolving.

### WDK-075 · Incompatible observation grain

**Critical** · consistency · version 0.1.0

Required inputs include `observation_grain`. Scope covers any row with comparable fields. Unit context is field-specific.

A declared row grain differs from general.observation_grain, or multiple row grains occur without a declared common grain.

Review source keys, mapping and observation grain before resolving.
