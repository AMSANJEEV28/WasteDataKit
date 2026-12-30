# Observation grain

Write down what one row represents before interpreting a check. Set `general.observation_grain` in your policy. Keep source-level `observation_grain` when supplied. The default is `unspecified`. Inspect WDK-075 for inconsistency.

| Example | Suggested key for review | Important constraint |
| --- | --- | --- |
| Household day | household ID and date | One household can have multiple pickups. |
| Trip category | trip ID and material | The same daily total may appear on every component row. |
| Vehicle trip | vehicle ID and trip ID | Compare a single load with capacity. |
| Facility batch | facility ID and batch ID | Match incoming stock, losses and outgoing material. |
| Village month | village code, period and stream | Separate days with no record from confirmed zero collection. |
| Zone observation | OPZ ID, date and survey ID | Verify CRSs, geometry and boundary ties. |

Keys are hypotheses until the data owner confirms them. For `vehicle_trip`, `trip` or `one_vehicle_per_trip` the capacity check can use a single trip. For aggregate records supply an explicit count of comparable trips. Never total repeated population or registered household counts across material rows. Split tables with mixed units of observation before deciding how to join or aggregate them.
