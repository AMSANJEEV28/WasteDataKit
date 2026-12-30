# External observations

The two small frozen extracts support repeatable offline compatibility checks. They contain aggregate observations. No coordinates, household records or personal data have been added. Agency attribution is retained below. The software licence covers the code. Consult the publishers' terms when reusing the original data.

## India

The Ministry of Environment, Forest and Climate Change reproduced Central Pollution Control Board (CPCB) figures in the annexure to [Rajya Sabha unstarred question 358](https://sansad.in/getFile/annex/267/AU358_HZOAc7.pdf?source=pqars) dated 6 February 2025. The extract covers the 2021–22 table on PDF pages 3–4. The source unit is tonnes per day. Exclude the national total because it is a different level of aggregation. Preserve generation, collection and processing as distinct rates.

The 36 names retain the annexure's source abbreviations. The extractor joins wrapped place names, two explicit non-reports for Bihar and the multi-line qualifier for Kerala. A reference to decentralised processing is left intact. Treat the fiscal calendar starting in April as an explicit analysis setting. There is no multiplication by 365. Rows identify their printed serial number. This is a single publication, and other releases can contain revisions.

The PDF is external. Given a local copy of the referenced version, run `python benchmarks/extract_india.py local-copy.pdf outputs/recreated.csv` after creating the output directory. The script requires the reviewed PDF digest and fails if layout checks disagree. It will only create a new file.

## United States

The [Department of Sanitation's DSNY Monthly Tonnage Data](https://data.cityofnewyork.us/d/ebb7-mvp5) is supplied via NYC Open Data. On 28 December 2026, the [default CSV endpoint](https://data.cityofnewyork.us/resource/ebb7-mvp5.csv) returned a single 1,000-row response. That response is preserved byte for byte. It is a slice, with 56 districts for July 2025 and 59 each month from August 2025 to November 2026. The endpoint is mutable. Re-fetching it may yield a different set of observations. See the [field metadata](https://data.cityofnewyork.us/api/views/ebb7-mvp5) and [NYC Open Data terms](https://opendata.cityofnewyork.us/overview/).

Use borough ID with community district as a composite district code. Keep leading zeroes. The experiment uses refuse collected from residences and institutions under the department's scope. It does not measure all waste generated. Values remain in source-reported tons. Missing organics fields remain missing. A partial month in this particular extract does not establish missed collection or a problem with the source agency.

## Replay

Both frozen inputs have verified SHA-256 values in `hashes.json`. From the repository root run `python benchmarks/public_records.py --output outputs/agency-checks`. The script performs no network operations and refuses an occupied directory. The agreement checks concern transcription, conversion and time-series preparation. They cannot establish whether source measurements were correct.
