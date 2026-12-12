# Reproduce the eligibility analyses

The six numbered Data 1–3 and Software 1–3 ZIPs and the small external launcher form the offline analytical release. Keep the original archive names. Install the dependencies in requirements.txt in Python 3.12. The tested interpreter was 3.12.16. Write into a new directory.

```sh
python -m pip install -r requirements.txt
python 09_NC_Reproduce_Extensions_v3.py --assets ./Supplementary --out ./replayed --plots
```

The launcher verifies its Data 3 and Software 3 archives, unpacks the software, validates four upstream archive hashes, runs the scripts listed in replay_plan.json in a clean directory, and compares every rebuilt CSV byte for byte with the copy in Data 3. Output is retained only after every check passes. Omit the optional plotting flag to run the numerical checks alone. The legacy archives hold their original internal path names and version identifiers, which the replay uses as data keys. Audit outputs use integer or exact rational comparisons where specified in the component scripts.

| Output directory | Contents |
| --- | --- |
| exposure | Linked EU policy categories, membership in bandwidths defined on both GDP vintages, benchmark irreducible disagreements by US cohort, and the population of counties whose statistical screens changed |
| figure1 | Empirical and illustrative source values for Figure 1. The figure contains two empirical panels and a constructed eight-region example. With the plot option this directory also contains the PDF and PNG. |
| printed_rows | Independent geometric extraction of the FY2016 eligible-area and civil-jurisdiction columns from the source PDF |
| robustness | Last-discrepancy records for ten historical cohorts, single-state count sensitivity and same-pool random-sample comparison |
| geography | Issued full-county and balance-list evidence, alternative reference definitions, row-level comparisons and audit endpoints for the FY2016 and FY2022 lists |
| stopping | Every attainable switch batch for each of the four primary roster-edition comparisons, one-look sampling calculations and Supplementary Table 41. The plot option also generates the switch figure. |
| annual_table | Supplementary Table 42, rebuilt from the annual summaries and panel edition metadata |
| state_linkage | Comparison of two linkages for the single contradictory FY2023 state code, by precision and schedule |
| transfer | County matches, eligible-area linkage and schedule results for the additional FY2017–FY2021 rosters |

The independent transfer checker reconstructs each schedule from the county panels with the Python standard library. It updates the two attainable off-diagonal cell maxima at each complete batch, checks unique identification from the remaining issued margins, then compares all three endpoints and the case counts with the two transfer summaries.

The late subdirectory contains a further set of retained annual county matches and schedule results from the later DOL rosters. The source notes give the vintage and target of each comparison.

The three additional archival figures can be rendered from the companion Source Data ZIP using the standalone script below. The plot writes Figure 3 and Supplementary Figures 5 and 6 as PNG, PDF and CSV.

```sh
python scripts/plot_archival.py ./Supplementary/03a_NC_Source_Data_261202_v3.zip ./archival_figures
```

The MIT license covers the study code. Public agency source materials retain their original terms. The data archive includes the source register, archived links, geographic definitions, dated local protocol, coverage inventory and output references.

## Eight-region demonstration

From the unzipped software directory, run `python scripts/demo_roster.py`. It needs only the Python standard library, uses the eight regions in Figure 1c and prints the D, I and C values for both example orders.
