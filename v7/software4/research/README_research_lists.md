# Research lists from successive statistical editions

This retrospective extension uses the same five panels, periods, group definitions and list sizes as the archived fixed-size comparisons in Supplementary Data 1, Part A. The lists are defined by the researchers. No agency designation, drought declaration or operational retrieval time is observed. A later or final release supplies a comparison target, with no assumption that it is error-free. The exact target counts are constructed from these lists for the replay. Their availability in another setting must be established separately.

## Reproduce the tables

Use Python 3.10 or later with the standard library. Keep the original Part A ZIP intact and pass its path as the first argument. The optional second argument is the output directory.

```
python replay_research_lists.py 03_NC_Supplementary_Data_1_Part_A_261213.zip results
```

The program verifies the ZIP digest, the hashes of the input extracts it reads, and the coverage and initial overlap of every roster against `core/published/primary_by_release.csv`. For the three economic panels it recomputes growth from the archived level extracts, checks exact scores in `core/input/economic_scores.csv.gz` and tests membership on both dates. For rainfall it uses archived exact one-degree means and verifies the grid geometry against the coordinate files. It does not download the original rasters or recalculate averages from native pixels. Source manifests and provider attribution are in `core/input/` and `core/INPUTS.md`.

## List definitions

For economic series, rank the within-edition change from the preceding period as 10,000 times the ratio of current to preceding levels minus 10,000. Select the lowest k scores across the full roster. Each comparison uses the same reference period for the initial and target lists.

| Panel | Reference periods | Units and groups | k | Initial and target releases |
| --- | --- | --- | --- | --- |
| UK payrolled employees | Oct 2022 to Aug 2025 | 179 local areas in 41 intermediate regions | 18 | First and 12 months later, using month-to-month seasonally adjusted growth |
| US personal income | 2018 Q1 to 2024 Q3 | 50 states and DC in eight BEA regions | 5 | First and fourth subsequent quarterly editions, using quarter-to-quarter growth |
| US county population | 2011–2017 and 2021–2023 | 2,909 and 3,100 counties or equivalents in 47 and 48 state-level groups | 291 and 310 | First and two annual vintages later, using annual growth |
| Eastern African rainfall | Jan 2024 to Dec 2025 | 64 one-degree cells in 16 blocks, 0–8° N and 34–42° E | 7 | Preliminary and final monthly rainfall |
| Southern African rainfall | Jan 2024 to Dec 2025 | 64 one-degree cells in 16 blocks, 12–20° S and 24–32° E | 7 | Preliminary and final monthly rainfall |

For rainfall, select the seven driest cells separately within each study window. The US and UK sources are the US Bureau of Economic Analysis, US Census Bureau, UK Office for National Statistics and HM Revenue and Customs. Monthly CHIRPS v2 values come from the Climate Hazards Center, University of California, Santa Barbara (Funk et al., Scientific Data 2, 150066, 2015, https://doi.org/10.1038/sdata.2015.66). The two windows use non-overlapping blocks of two by two cells on each eight-by-eight grid. Each one-degree mean represents 400 native cells. The benchmark for a period is fixed across all orders.

## Audit and outputs

The initial distance is absolute distance to the midpoint of the kth and (k + 1)th ordered initial scores. Neither the initial nor target list splits a tie. Group totals give the exact number of selected members in each group in the target edition. Within a group any assignment of those slots to uninspected units is admissible after accounting for the inspected labels. The list-size-only sensitivity replaces the groups with a single group of size n and k selected slots. The ranking by distance is unchanged.

The three orders use distance throughout, defer the initial modal category in each group from the start, or inspect the closest 10% before deferring each group's remaining modal category. The last two orders use distance within each tier. A tied mode defers nonmembers (code 0). Equal full priority keys are a single batch. The two-stage switch and inspection budgets round up and include all ties. The same order can continue after certification for the fixed-budget comparisons.

For each group, the maximum number of residual discrepancies equals the smaller of the number of initial members and remaining target nonmembers plus the smaller of initial nonmembers and remaining target members, all on the uninspected set. C is the first batch endpoint where the sum over groups is zero. D is the endpoint of the final observed discrepancy batch, or zero for an unchanged list. I and H are the first batch endpoints with only one or zero distinct categories left per group for the target and initial memberships, respectively. The replay checks C = max(D, I) = max(D, H) at the individual roster level.

- `research_lists_by_period.csv` has one row per list and order. The columns n and k give roster and list sizes. Overlap counts positions selected in both releases. Changes count entries and exits individually. The gap is C minus D. The columns inspected10 and inspected20 give actual openings at nominal 10% and 20% budgets. Hits count changes found by those points.
- `research_lists_summary.csv` sums the same quantities by panel and order. The columns beginning with C count periods satisfying the named condition. Changed periods contain at least one membership difference. Apply the stopping identities separately to each period before summing.
- `research_lists_counts_by_period.csv` compares distance order under group counts and list size alone. Extra openings equal C for list size alone minus C for group counts.
- `research_lists_counts_summary.csv` reports the same sensitivity for all dates and for changed dates alone. Each row sums per-period endpoints. The two scopes overlap. The suffixes groups and size denote the two information conditions.

All 120 rosters enter the distance-order analysis. Comparisons that need historical variance may have fewer eligible dates. A single exchange counts as two changes. Unchanged dates have D = 0, so the changed-date subset is shown separately. The series reuse periods, locations or data sources. The descriptive counts carry no independent-trial interpretation.
