# Application guide

## Public sample workspace

[Open the live demo](https://wastedatakit.streamlit.app/). **Waste pickups** starts with ten fictional records. Seven need checking. The question mark opens a short guide. On a phone, tap a record to open or close its details right below it.

1. **Try a fix.** The collection slip for record 006 says “Plastic”. Tap **Fix spelling**. Six records now need checking, and all ten are still there. **Undo fix** restores the first example. Only this example has a second slip confirming the correction.
2. **Check a possible repeat.** Records 001 and 002 show 12 kg and 12,000 g on the same trip. These weights are equal. The trip sheet could tell you whether they were separate loads. We kept both.
3. **Compare the records.** Open **All records** and switch between **Before** and **After**. Tap an entry to see both versions side by side. **History and rules** shows what changed and why a record needs checking.
4. **Read the score.** Tap **Score** to compare the data before and after cleaning. Individual values can pass many checks even when several records need attention. Only three areas could be scored in this sample. Their weights account for 55% of the planned score.
5. **Try another sample.** Open the **Waste pickups** menu and choose **Village records**. Tap the search icon to find a place or ID, or choose one type of issue. Close the search to clear the filters.
6. **Keep a copy.** Tap **Download**. Choose **Summary report** for a PDF, **Cleaned records** for a spreadsheet or **Full results** for a ZIP. Files include the complete selected sample, even if you filtered it. **About these files** shows the run ID for comparison with the ZIP.

The [Streamlit example](installation.md#sample-workspace) processes only these fictional samples. Switching examples or reloading the page starts over. The demo does not collect reviewer responses.

If a download fails, open **Download** and expand **Trouble saving on your phone?** for links to the matching example on [ChatGPT Sites](https://wastedatakit.novelauk512.chatgpt.site). Those files come from an earlier run with a different ID and timestamp. Keep the files from each run together.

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
