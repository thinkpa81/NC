# Reproducing the 261217_v7 comparisons

Run all commands below **from the repository root** with CPython 3.12. Keep assertions enabled. Use a fresh output directory for each replay.

## Public data and code

Source Data v7 updates the fourth column heading in Supplementary Table 14 to “Maximum further differences after check 23”. All data values are unchanged. Supplementary Software 4 and both plotting archives retain their original v6 filenames and contents. The v6 Source Data filename in the archived Software 4 README refers to the earlier display files. Use the v7 Source Data ZIP for this version. The [file map](source_data/README.txt) identifies the calculation or historical input for each display.

| Download | Browse |
| --- | --- |
| [Source Data](archives/03a_NC_Source_Data_261217_v7.zip) | [24 CSV files](source_data/) and the [numbering crosswalk](source_data/README.txt) |
| [Supplementary Software 4](archives/04d_NC_Supplementary_Software_4_261217_v6.zip) | [Scripts, expected outputs and baseline input](software4/) |
| [Figure 4 code](archives/06c_NC_Figure_4_Code_261217_v6.zip) | [Rendering script](figure4/render_figure_4.py), [input](figure4/Figure_4.csv) and [reference PDF](figure4/Figure_4.pdf) |
| [Supplementary Figure 1 code](archives/06d_NC_Supplementary_Figure_1_Code_261217_v6.zip) | [Rendering script](supplementary_figure1/render_supplementary_figure_1.py), [input](supplementary_figure1/Supplementary_Figure_1.csv) and [reference PDF](supplementary_figure1/Supplementary_Figure_1.pdf) |

[ARCHIVE_SHA256SUMS.txt](ARCHIVE_SHA256SUMS.txt) identifies all 13 study archives for provenance. The public checks read only the four linked here.

### Supplementary table numbers

| Earlier v5 label | Current v7 label | Contents |
| --- | --- | --- |
| 10a | [10](source_data/Supplementary_Table_10.csv) | Discovery and certification under two orders |
| 10b | [11](source_data/Supplementary_Table_11.csv) | Separate and paired bounds |
| 10c | [12](source_data/Supplementary_Table_12.csv) | Ties for the most frequent category |
| 11–14 | 13–16 | Sampling, revision constraints, all-period comparisons and source checks |

The four main figures, three main tables, one supplementary figure and 16 supplementary tables each have a CSV. After mapping the names, 23 CSVs match the v5 files byte for byte. The remaining CSV differs only in the column heading described above.

## Checks that need no separately supplied inputs

```sh
python v7/verify.py
python v7/software4/run_checks.py --demo
python v7/software4/orders/tiny_check.py tiny_v7
python v7/cost_check.py
```

The verifier checks stored results against the display files. The small-case test enumerates 156,096 paired assignments in 101,301 configurations and checks both endpoints. Compare its output with [the expected counts](software4/orders/tiny_check.csv). The cost test checks both extrema in 1,500 seeded configurations using all 12,496 feasible assignments within them. These are implementation tests. They supply no observed retrieval costs.

## Rebuild Figure 4 and Supplementary Figure 1

Install the pinned requirements in a fresh virtual environment. Both plots can be regenerated from the included data.

```sh
python -m pip install -r v7/requirements.txt
python v7/figure4/render_figure_4.py --build-from v7/software4/orders --out figures_v7
python v7/supplementary_figure1/render_supplementary_figure_1.py --out figures_v7
```

Both scripts write a vector PDF and a 600 dpi PNG. The first also rebuilds the plotting CSV for comparison with [Figure_4.csv](source_data/Figure_4.csv). The second uses [all 9,561 switching points](source_data/Supplementary_Figure_1.csv) and checks the identities for discovery, identification and certification. Fonts or rendering libraries can affect the graphic files. [Reference hashes](FIGURES_SHA256SUMS.txt) identify the study environment’s output.

## Numerical replay with the study inputs

Use the same environment. Point `--inputs` at a directory containing the original seven ZIPs for Supplementary Data 1 (Parts A and B), Data 2 and 3, and Software 1–3. Keep their original names and bytes. The [input manifest](software4/INPUT_SHA256SUMS.txt) also lists an eighth input, the baseline Source Data ZIP already provided inside Software 4. The `archives` directory of the full study package can be used directly.

```sh
python v7/verify.py --inputs /path/to/archives --replay replay_v7
```

The command verifies input hashes, stages copies in a new directory, reruns the eleven core outputs and the two extensions for Supplementary Tables 11 and 12, compares all 24 display CSVs, rebuilds both figures and runs [an independent check](verify_paired_v7.py) of the order bounds. The latter reads the linked records and computes the earliest feasible discrepancy for each candidate witness. Use the command below to repeat just that check on the staged results.

```sh
python v7/verify_paired_v7.py replay_v7/inputs --replay replay_v7/results
```

The separate historical restoration procedure is documented in the [earlier repository guide](https://github.com/thinkpa81/NC/blob/32f5e5a12da6a881ca28a3ee6a038f2aa691c645/README.md). The v7 commands above require no R script. Source restrictions and archival details are recorded in [SOURCES.md](../SOURCES.md).
