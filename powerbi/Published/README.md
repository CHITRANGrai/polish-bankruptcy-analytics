# Polish credit screening | Power BI

Author: Chitrang

Open [Poland.pbix](Poland.pbix) in Power BI Desktop. The data snapshot is embedded. No refresh or sign-in is required to explore it locally.

Separate forecast samples   /   Ratios use total assets as denominator. Horizon differences do not track the same firms.

- **Executive Summary**: filter the four cards and two charts using the three dropdowns. Select a chart mark to cross-filter.
- **Deep Dive**: compare the distributions and use the segment table to inspect the underlying groups.
- **Details**: filter and sort individual records. Filters are local to each page.

## Validation

Saved with Power BI Desktop and reopened as a PBIX. Checked all three page views, the embedded model, and 12 DAX measures against independent aggregations of the analysis records, overall and in each of 3 dimension filters. Filter definitions, DAX queries and expected results are in [checks.json](checks.json). Displayed values can be rounded.

SHA-256: `14409b11e734d8a9fd8ca9e63897205d718444064da44a0ce8b66480bb7a648c`

## Measures and full-sample values

- **Bankruptcy rate**: `AVERAGE(Activity[Bankruptcy flag])` — 0.048174
- **Statements**: `COUNTROWS(Activity)` — 43,405
- **Positive labels**: `SUM(Activity[Bankruptcy flag])` — 2,091
- **Median leverage**: `MEDIAN(Activity[Leverage])` — 0.4719
- **Median EBIT ratio**: `MEDIAN(Activity[EBIT ratio])` — 0.059634
- **Median net return**: `MEDIAN(Activity[Net return])` — 0.04966
- **Median equity ratio**: `MEDIAN(Activity[Equity ratio])` — 0.50597
- **High leverage share**: `AVERAGE(Activity[High leverage])` — 0.237943
- **High leverage rows**: `SUM(Activity[High leverage])` — 10,326
- **Forecast samples**: `DISTINCTCOUNT(Activity[Horizon])` — 5
- **Minimum leverage**: `MIN(Activity[Leverage])` — -430.87
- **Maximum leverage**: `MAX(Activity[Leverage])` — 480.96

## Editable project

The [Poland.pbip](Poland.pbip) here is the source for this report. The original scaffold one directory up is separate. The csv folder is a snapshot. To refresh on another computer, update the local File.Contents paths in Power Query or the source TMDL tables to that folder, then use Home → Refresh. Rebuilding the repository's original analysis does not overwrite this release.
