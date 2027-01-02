# Application guide

## Public sample workspace

[Open the live demo](https://wastedatakit.streamlit.app/) on your phone. It opens the **Trip register** in your browser. Both registers contain fictional observations. You can explore the examples without uploading anything.

1. Select **002**. The source says 12,000 g, which equals 12 kg. Two records now look alike. Check the trip evidence before treating them as duplicates.
2. Choose **Try a correction**. In this example a second slip confirms that “Plstic” means Plastic. Tap **Confirm Plastic**. All 10 records remain, and the number needing review falls from 7 to 6. **Undo correction** returns to the original run.
3. Choose **Quality**. The trip example measures 55% of the configured score weight. A high score can coexist with serious issues such as a negative quantity. Inspect **For review** before using the data.
4. Choose **Export** and tap **Quality report · PDF** or **Reproducibility bundle · ZIP**. Files reflect the selected run, including the example correction when active. Filters only change what is on screen. **Run information** shows the run ID for comparison with the bundle.
5. Switch to **Village register** for a larger synthetic sample. Search for a village or filter by finding.

The [Streamlit example](installation.md#sample-workspace) runs WasteDataKit on a server and caches only these examples. Reloading resets the view. The demo does not collect reviewer responses.

If your browser has trouble saving a file, open **Export** and expand **Trouble saving on your phone?** for links to the matching example on [ChatGPT Sites](https://wastedatakit.novelauk512.chatgpt.site). Those files are from an earlier run with a different ID and timestamp. Keep the files from each run together.

## Local application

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

For short registers, select **Fields identifying one event within each group**. Only use keys that identify the same event across copies. With a regular minimum above four, enable **Check short histories** and choose the lower limit. Click **Preview selected operations**. Expand **Why could some readings be unassessed?** to see comparison statuses and median bounds before confirmation. The [worked example](short-history.md) explains the effect of repeated and inconsistent slips.

## Compare reporting populations

In the local workspace, upload `datasets/public/india-state-tpd.csv`. Open **Quality Analysis → Compare reporting populations**. Choose `state`, `financial_year`, `generated_tpd`, `collected_tpd` and `tonne/day`. Select **Compare the selected source fields**. Check the two excluded rows and the 34 paired areas. Switching the outcome to `processed_tpd` gives 35 paired areas. [See how both percentages are calculated](reporting-coverage.md). You can download the summary and the row evidence separately.

## Check a weighing register

In the full local application, import the fictional file `datasets/examples/instruments.csv`. In Cleaning Studio, open **Dated weighing records** and select **Check recorded units by instrument**. Paste the keys and values under `instrument_register` from `examples/instruments.yaml`. Omit the outer `units` and `instrument_register` keys. Clear any project default unit. Preview the run and inspect the record for 2 February from scale 001. Only confirm the policy once its date boundaries and source references agree with your register. See [the eight readings](instruments.md) for the expected decisions.
