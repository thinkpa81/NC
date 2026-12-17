# Aggregate counts can guide inspection order when verifying historical classifications

**Soonho Jang and Eung-Kyo Suh** · Article **261217_v9** · Research software and Source Data **261217_v7**

The v9 manuscript and Supplementary Information clarify how the authors used AI tools and describe their responsibilities. The study data, analysis code and numerical results are unchanged. The [fixed study snapshot](https://github.com/thinkpa81/NC/tree/a07baba76a9843cdce9f6807c89a34ba90de6ff1/v7) contains the public verification files.

Use the [v7 reproduction guide](v7/) and [current Source Data](v7/source_data/) for Supplementary Tables 1–16 and Supplementary Figure 1. Source Data v7 clarifies one column heading in Supplementary Table 14. The three software and plotting archives retain their original `261217_v6` filenames and contents. The [v5 guide](v5/) preserves the earlier table numbers.

Can aggregate counts help choose between two inspection orders before individual decisions are revealed? This study compares two fixed inspection orders on the same unknown list, given exact group counts and free assignment of reference categories within each group. Published European funding decisions and US county designations provide retrospective tests. Exploratory comparisons cover payroll employment, income, population and rainfall.

Under the specified rule for breaking ties, [separate bounds](v7/source_data/Supplementary_Table_11.csv) leave all 13 comparisons unresolved. Comparing the orders on the same list identifies an order guaranteed to require no more checks in eight comparisons. These include one guaranteed tie, six cases favouring immediate deferral or a tie, and one favouring two-stage inspection or a tie. In the other five comparisons either order can finish first.

## Run the public checks

From the repository root, run the following commands with Python 3.12 and the standard library. They work offline on a fresh checkout.

```sh
python v7/verify.py
python v7/software4/run_checks.py --demo
python v7/cost_check.py
```

The first command checks the four published ZIP files, their extracted contents and the two reference PDFs, then traces the 24 display CSVs to the original extracts and the archived calculations. The eight-region demonstration reports last physical discovery, identification of the remaining labels and certification of agreement in that order. Its two inspection orders give (2, 5, 5) and (8, 4, 8). The final command checks the extension to known cumulative costs by enumerating assignments within simulated configurations.

## Read the comparisons

The [Figure 4 data](v7/source_data/Figure_4.csv) give checks under two-stage inspection minus checks under immediate deferral of the most frequent reconstructed category. A negative value favours two-stage inspection. The endpoints are attainable differences conditional on the counts and priorities. They carry no probability weights.

| Result | Files |
| --- | --- |
| Exact comparison of two orders | [Derivation](v7/software4/orders/ORDER_BOUNDS.md) · [Algorithm](v7/software4/orders/possible_order_gains.py) · [Figure 4 PDF](v7/figure4/Figure_4.pdf) |
| Early detection and checks to certify agreement | [Supplementary Table 10](v7/source_data/Supplementary_Table_10.csv) |
| Separate bounds and paired bounds on the same list | [Supplementary Table 11](v7/source_data/Supplementary_Table_11.csv) · [Method](v7/software4/paired_comparison/) |
| Sensitivity to the rule for tied modal categories | [Supplementary Table 12](v7/source_data/Supplementary_Table_12.csv) · [Method](v7/software4/modal_ties/) |
| Economic and rainfall lists | [Table 3](v7/source_data/Table_3.csv) · [Supplementary Table 15](v7/source_data/Supplementary_Table_15.csv) |
| Discovery and certification at 9,561 switching points | [Supplementary Figure 1 PDF](v7/supplementary_figure1/Supplementary_Figure_1.pdf) · [Data](v7/source_data/Supplementary_Figure_1.csv) · [Code](v7/supplementary_figure1/) |
| Current study files | [24 CSVs and crosswalk](v7/source_data/) · [Software 4](v7/software4/) · [Figure 4 code](v7/figure4/) · [Downloadable archives](v7/archives/) |

Under the primary rule, a tie for the highest frequency is resolved by deferring the lowest category code. For Europe each order separately permits 76 to 235 checks, but the orders tie on every compatible common list. Deferring the highest code instead changes the European bounds to −64 and +39. Across 13 comparisons, reversing the convention changes the bounds in six cases and the observed difference in two.

See the [v7 reproduction guide](v7/README.md) for independent enumeration, figure generation and the full 13-output replay with the separately supplied inputs. The input archives remain subject to the providers’ terms. The public files exclude the third-party source collections and editorial correspondence.

## Earlier analyses

The [original analysis](https://github.com/thinkpa81/NC/tree/7d3c145d97c8e05dd576e9918778b3ee317e451f) and [Figures 1 and 2 workflow](https://github.com/thinkpa81/NC/tree/32f5e5a12da6a881ca28a3ee6a038f2aa691c645) remain available. The root-level `code/`, `tables/`, `source_data/`, `check_tables.py`, `reproduce.py` and `RELEASE_SHA256SUMS.txt` retain their historical numbering. Use [v7](v7/) for current display numbers. The first three main figure datasets match the corresponding earlier files byte for byte. The [v5 snapshot](https://github.com/thinkpa81/NC/tree/e12f6f1d884e22112b4be468fdca2369b675e45c) retains the previous numbering.

To check the original tables and redraw Figures 1 and 2 from the original archive, run these commands in a separate Python 3.12 environment.

```sh
python check_tables.py
python -m pip install -r requirements.txt
python code/render_figures.py source_data/03a_NC_Source_Data_261202_v3.zip --out Figures
```

The [historical guide](https://github.com/thinkpa81/NC/blob/32f5e5a12da6a881ca28a3ee6a038f2aa691c645/README.md) documents restoration of the original study materials and the additional inputs for that workflow.

## Citation and terms

Cite the authors, version and exact commit used. See [CITATION.cff](CITATION.cff) and [SOURCES.md](SOURCES.md). The [MIT licence](LICENSE) covers the authors’ software. Data and third-party materials retain their original terms.
