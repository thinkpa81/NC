# Source and licence notes

## Version 261217_v7

The [four public archives](v7/archives/) include v7 Source Data and three unchanged software and plotting archives from v6. The [manifest](v7/ARCHIVE_SHA256SUMS.txt) records all 13 archive hashes for provenance. The current [file map](v7/source_data/README.txt) identifies the source of each of the 24 tables and figures. Supplementary Tables 10–12 correspond to v5 Tables 10a–10c, and Tables 13–16 correspond to v5 Tables 11–14. Only the fourth column heading in Supplementary Table 14 has changed after this renumbering. All data values are unchanged. The two plotting archives provide the inputs and scripts for [Figure 4](v7/figure4/) and [Supplementary Figure 1](v7/supplementary_figure1/).

The full numerical replay requires seven additional input archives supplied with the study. See the [reproduction guide](v7/) for commands and scope. The conditions for interpretation and the provider terms below also apply to v7.

## Version 261217_v5

The [archive manifest](v5/ARCHIVE_SHA256SUMS.txt) records SHA-256 digests for the full study package. The [public subset](v5/archives/) contains v5 Source Data, Supplementary Software 4 and the Figure 4 plotting code. The [crosswalk](v5/source_data/README.txt) describes the v5 numbering. The historical Source Data archive nested in Software 4 is an unchanged computational input.

The paired bounds, separate-order comparison and modal-tie sensitivity were added retrospectively. The economic and rainfall results concern research-defined lists. See the [panel descriptions](v5/software4/research/README_research_lists.md) and [policy calculation notes](v5/software4/policy/README.md). The examination of published rosters masks individual assignments after counting group totals. The checks measure records opened, with no measured administrative costs or payment changes.

## Original study materials

The checksums in [RELEASE_SHA256SUMS.txt](RELEASE_SHA256SUMS.txt) identify the nine original archives. The display-level Source Data file is included here. Other paths below refer to the separately supplied research materials and additional source-verification archives. The numerical launcher uses the original archive names.

| Agency or series | Trace the exact file or edition |
| --- | --- |
| European regional classifications and regional accounts | See the Article's Methods and references, the legal decision and Eurostat input records in Supplementary Data 1, including the `policy/` directory. |
| US Department of Labor FY2016 designation | The public list gives eligible jurisdictions in the first column. [Official list](https://www.dol.gov/sites/dolgov/files/ETA/lsa/pdfs/2015-2016_Labor_Surplus_Areas.pdf) · [Federal Register notice](https://www.govinfo.gov/content/pkg/FR-2015-10-06/pdf/2015-25311.pdf). |
| FY2016 US geography and statistical denominators | Supplementary Data 1 includes `uslsa/package/input/census_counties_v2020.csv` and `audit_v12/raw/USDA_ERS_2017.xls`. Supplementary Data 2 supplies state, printed county name, page, FIPS and any special linkage note. Preserve leading zeroes when importing FIPS. [Census geographic changes](https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2015/geography-changes.html). |
| FY2022 designations and Bureau of Labor Statistics editions | Supplementary Data 1 includes `uslsa/package/input/sources.csv` with file, digest, publisher URL and archived retrieval. The corrected DOL workbook and the relevant BLS workbooks are in the same directory. |
| UK ONS and HMRC regional payroll, US BEA income, Census data and other archived series | Supplementary Data 1 includes `core/INPUTS.md` and `core/external_sources.csv`. The two companion workbook ZIPs carry the agency workbooks and manifests. The ONS source notes describe Crown copyright and the applicable Open Government Licence. [ONS terms](https://www.ons.gov.uk/aboutus/transparencyandgovernance/websiteconsumerguide/termsandconditions). |
| Spanish programme records, rainfall and additional comparisons | See `decision/raw/`, `revision_v2/raw/SOURCES.md`, `robustness/raw/climate_sources.csv` and the original attribution text in `robustness/raw/README-CHPclim.txt` inside Supplementary Data 1. |

The MIT licence in this repository applies to the authors' software. Registry, legal, statistical and other third-party inputs retain the terms of their individual providers. The methods and study limitations are described in the article and its Supplementary Information.

Supplementary Data 3 documents the eight-region worked example, EU exposure and bandwidth comparisons, the original geographic units in the US lists, historical transfer-year inputs and the full ordering sweep. See its source records and the accompanying Supplementary Software 3 for exact geographic definitions, statistical editions and replay instructions. 

The ten historical transfers are retrospective. Supplementary Data 3 preserves the local protocol dated 2 December 2026. Its SHA-256 identifies its content. The release contains no independent timestamp, external registration receipt or commit history establishing timing of outcome access. New robustness tables retain both the threshold-distance and two-stage opening positions for last discrepancies; enumerate one uncertain state total under the specified binary model; and compare the randomized clean-sample branch with a complete check of the same nonmodal pool.

## Historical unemployment workbook

The USDA Economic Research Service lists the County-level Data Sets in its official catalogue. The archived workbook credits the BLS Local Area Unemployment Statistics programme and dates its 2010–2016 update to June 2017 (Variable Descriptions, row 59). The 1,420,800-byte workbook in Supplementary Data 1 is byte-identical to the publicly accessible copy in a repository commit dated 29 September 2017. Its SHA-256 is `b08441be301b396bfaf0f17ccbc6b2f884024b6922bf3b9e5b5f3e0c9f63dcf7`. The catalogue identifies the data product. The commit-pinned mirror provides the specific workbook bytes used in this replay. [USDA ERS catalogue](https://www.ers.usda.gov/data-products/county-level-data-sets/county-level-data-sets-download-data) · [Preserved workbook](https://github.com/wuxiaohua1011/webdataproject1/blob/c0da025c5492a8f37e17a27d7d5c1560d768775f/Unemployment.xls).

## School-meal verification illustration

The USDA study page lists the summary and the full report. The archived report documents the administrative discrepancy in Appendix Table B.3, footnote a. [USDA study page](https://fns-prod.azureedge.us/research/cn/study-nonresponse-school-meals-application-verification-process) · [Archived report](https://www.govinfo.gov/content/pkg/GOVPUB-A98-PURL-gpo222393/pdf/GOVPUB-A98-PURL-gpo222393.pdf).

## Archived editions and fiscal-year notices

The July 2019 regional accounts reproduce the 240 categories in the European legal annex. The [GDP series](https://doi.org/10.2908/NAMA_10R_2GDP) and the [population series](https://doi.org/10.2908/NAMA_10R_3POPGDP) have separate dataset identifiers. Supplementary Data 1 supplies the dated inputs used in the reconstruction.

For the US comparisons, the [LAUS methods notice for 2025](https://www.bls.gov/lau/geography-and-data-changes-in-2025.htm) documents the benchmark changes. The [BLS annual revisions notice](https://www.bls.gov/lau/launews1.htm) describes the subsequent update published in May 2026. Dated county counts used in the comparison include an August 2025 ALFRED vintage. The Census Vintage 2020 estimates provide the 1 July 2019 population weights.

The table links the individual Federal Register notices used for the FY2015–FY2021 historical comparisons. Supplementary Data 1 retains the notices and source checksums in `audit_v11/raw/`.

| Fiscal year | Federal Register document |
| --- | --- |
| FY2015 | [2014-22012](https://www.govinfo.gov/content/pkg/FR-2014-09-16/html/2014-22012.htm) |
| FY2016 | [2015-25311](https://www.govinfo.gov/content/pkg/FR-2015-10-06/html/2015-25311.htm) |
| FY2017 | [2016-23462](https://www.govinfo.gov/content/pkg/FR-2016-09-29/html/2016-23462.htm) |
| FY2018 | [2017-20977](https://www.govinfo.gov/content/pkg/FR-2017-10-02/html/2017-20977.htm) |
| FY2019 | [2018-19905](https://www.govinfo.gov/content/pkg/FR-2018-09-13/html/2018-19905.htm) |
| FY2020 | [2019-20849](https://www.govinfo.gov/content/pkg/FR-2019-09-25/html/2019-20849.htm) |
| FY2021 | [2020-24153](https://www.govinfo.gov/content/pkg/FR-2020-11-02/html/2020-24153.htm) |

The [CHIRPS study](https://doi.org/10.1038/sdata.2015.66) describes the precipitation product, and the [CHPclim study](https://doi.org/10.5194/essd-7-275-2015) describes the background climatology. The study's own seven-of-64-cell selection is documented in the Supplementary Information and reproduced from Supplementary Data 1 and Supplementary Software 1.
