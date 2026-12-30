# Local application guide

Run `wdk app`. Use the local URL printed in your terminal. Choose **Explore a synthetic example** to learn without uploading anything.

![Local start page](assets/home.png)

## From upload to evidence

1. Open **Import Data**. Choose one observation table or a set of identical-schema delimited extracts. Confirm the common grain and compatible units before combining. Set delimiter, header, workbook sheet, date order, markers, grain and known spatial reference. Optionally attach a study boundary and OPZ layer. Inspect the source preview, then load. Importing a new source replaces the current working result.
2. In **Dataset Explorer**, switch between source and processed views. Search, filter and page through the records. In **Column Mapping**, compare original labels with suggestions. Resolve collisions. Preview and confirm changes before relying on the results.
3. Start with **Data Health**. Look for critical errors, unavailable checks and gaps. **Cleaning Studio** offers 13 operations. Adjust the applicable settings and preview a run. Confirm it only after inspecting the proposed output. The next run starts from the same source.
4. In **Waste Categories**, review ambiguous terms, distinguish streams from materials and export accepted aliases. Use **Validation Rules** to read the logic before changing thresholds or disabling checks.
5. In **Missing Data**, set a method and group support for a field only when defensible. In **Duplicates**, compare conflicting fields and keep legitimate repetitions. Preserve the original row links for any exclusion.
6. Use **Anomaly Detection** for contextual methods. Examine the supporting reference size and thresholds. In **Spatial Validation** load local layers, inspect shared edges and compare declared zone identifiers. Use **Feature Engineering** to select indicators with matching denominators.
7. In **Quality Analysis** inspect effective weights, score change, groups and simulated sensitivity. Use **Review Centre** to record decisions and corrections. **Transformation History** shows evidence for the current run. Recheck the score and open issue table.
8. In **Reports and Export**, choose an individual table or build the ZIP. Check the manifest and save your YAML. The separate reduced CSV option supports explicit privacy transformations. A complete ZIP can still contain identifying information.

![Preview of the ten-row acceptance table during a local import](assets/import.png)

## Session and research tools

**Synthetic Data Generator** saves a fictional reference, corrupted copy and separate ledger. The workspace receives only the observations. **Benchmarking** runs controlled experiments after an explicit start. Download results before leaving the session. **Configuration** accepts validated YAML with inline taxonomy and uploaded layers. **Documentation** and **About** include a local introduction, authorship and version.

Navigation preserves confirmed work during the session. Changing pages can discard an unconfirmed preview. The latest run has a detailed event log, with summaries for the session. Save each important state separately. Reset clears the temporary workspace. Closing or losing the session can also discard unsaved changes. No shared persistent history or authentication service is supplied.

## Working with monthly extracts

Open the supplied `datasets/public/nyc-district-month.csv` locally. In Cleaning Studio, use `month` as a monthly period label, enable the calendar gap check and use both `borough_id` and `communitydistrict` as grouping fields. Keep reports in the original source tons. For other registers, enter only verified source units in the optional unit list. Inspect the preview before confirming the policy. See [the paired forecast example](public-data.md).

## Interpreting an unexpected mass

In Cleaning Studio, choose **Compare unit scales within** only if you can identify a defensible comparison group. For a daily material register, use village and standardised material within a single measurement basis. Inspect the median, peer count and ratio in Dataset Explorer. Open **Review Centre** and choose `UNIT-SCALE` to inspect an exceptional value. Use the original collection book to verify the unit or mark the record as a valid exception. Read [the interval definitions](units.md) before changing the multiplier.
