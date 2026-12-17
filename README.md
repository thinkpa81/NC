# Verifying historical classifications from revised statistics and aggregate counts

**Soonho Jang and Eung-Kyo Suh** · Research software and Source Data · **261217_v5**

How many individual records must be checked to establish that a reconstructed list contains no further discrepancies? This study compares two fixed inspection orders on the same unknown list, given exact group counts and free assignment of reference categories within each group. Published European funding decisions and US county designations provide retrospective tests. Exploratory comparisons cover payroll employment, income, population and rainfall.

## Run the public checks

From the repository root, run the following commands with Python 3.12 and the standard library. They work offline on a fresh checkout.

```sh
python v5/verify.py
python v5/software4/run_checks.py --demo
python v5/cost_check.py
```

The first command checks the three published ZIP files and their extracted contents, then traces the 24 display CSVs to the original extracts and the archived calculations. The eight-region demonstration reports last physical discovery, identification of the remaining labels and certification of agreement in that order. Its two inspection orders give (2, 5, 5) and (8, 4, 8). The final command checks the extension to known cumulative costs by enumerating assignments within simulated configurations.

## Read the comparisons

The [Figure 4 data](v5/source_data/Figure_4.csv) give checks under two-stage inspection minus checks under immediate deferral of the most frequent reconstructed category. A negative value favours two-stage inspection. The endpoints are attainable differences conditional on the counts and priorities. They carry no probability weights.

| Result | Files |
| --- | --- |
| Exact comparison of two orders | [Derivation](v5/software4/orders/ORDER_BOUNDS.md) · [Algorithm](v5/software4/orders/possible_order_gains.py) · [Figure 4 PDF](v5/figure4/Figure_4.pdf) |
| Early detection and checks to certify agreement | [Supplementary Table 10a](v5/source_data/Supplementary_Table_10.csv) |
| Separate bounds and paired bounds on the same list | [Supplementary Table 10b](v5/source_data/Supplementary_Table_10b.csv) · [Method](v5/software4/paired_comparison/) |
| Sensitivity to the rule for tied modal categories | [Supplementary Table 10c](v5/source_data/Supplementary_Table_10c.csv) · [Method](v5/software4/modal_ties/) |
| Economic and rainfall lists | [Table 3](v5/source_data/Table_3.csv) · [Supplementary Table 13](v5/source_data/Supplementary_Table_13.csv) |
| Current study files | [24 CSVs and crosswalk](v5/source_data/) · [Software 4](v5/software4/) · [Figure 4 code](v5/figure4/) · [Downloadable archives](v5/archives/) |

Under the primary rule, a tie for the highest frequency is resolved by deferring the lowest category code. For Europe each order separately permits 76 to 235 checks, but the orders tie on every compatible common list. Deferring the highest code instead changes the European bounds to −64 and +39. Across 13 comparisons, reversing the convention changes the bounds in six cases and the observed difference in two.

See the [v5 reproduction guide](v5/README.md) for independent enumeration, figure generation and the full 13-output replay with the separately supplied inputs. The input archives remain subject to the providers’ terms. The public files exclude the third-party source collections and editorial correspondence.

## Earlier analyses

The [original analysis](https://github.com/thinkpa81/NC/tree/7d3c145d97c8e05dd576e9918778b3ee317e451f) and [Figures 1 and 2 workflow](https://github.com/thinkpa81/NC/tree/32f5e5a12da6a881ca28a3ee6a038f2aa691c645) remain available. The root-level `code/`, `tables/`, `source_data/`, `check_tables.py`, `reproduce.py` and `RELEASE_SHA256SUMS.txt` retain their historical numbering. Use [v5](v5/) for current display numbers. The first three main figure datasets match the corresponding earlier files byte for byte.

To check the original tables and redraw Figures 1 and 2 from the original archive, run these commands in a separate Python 3.12 environment.

```sh
python check_tables.py
python -m pip install -r requirements.txt
python code/render_figures.py source_data/03a_NC_Source_Data_261202_v3.zip --out Figures
```

The [historical guide](https://github.com/thinkpa81/NC/blob/32f5e5a12da6a881ca28a3ee6a038f2aa691c645/README.md) documents restoration of the original study materials and the additional inputs for that workflow.

## Citation and terms

Cite the authors, version and exact commit used. See [CITATION.cff](CITATION.cff) and [SOURCES.md](SOURCES.md). The [MIT licence](LICENSE) covers the authors’ software. Data and third-party materials retain their original terms.
