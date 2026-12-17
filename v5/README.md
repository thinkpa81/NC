# Reproducing the 261217_v5 comparisons

Run all commands below **from the repository root** with CPython 3.12. Keep assertions enabled. Use a fresh output directory for each replay.

## Public data and code

| Download | Browse |
| --- | --- |
| [Source Data](archives/03a_NC_Source_Data_261217_v5.zip) | [24 CSV files](source_data/) and the [numbering crosswalk](source_data/README.txt) |
| [Supplementary Software 4](archives/04d_NC_Supplementary_Software_4_261217_v5.zip) | [Scripts, expected outputs and baseline input](software4/) |
| [Figure 4 code](archives/06c_NC_Figure_4_Code_261217_v5.zip) | [Rendering script](figure4/render_figure_4.py), [input](figure4/Figure_4.csv) and [reference PDF](figure4/Figure_4.pdf) |

The three ZIPs have the same SHA-256 digests as their counterparts in the study package. [ARCHIVE_SHA256SUMS.txt](ARCHIVE_SHA256SUMS.txt) identifies all twelve study archives for provenance. The public checks read only the three linked here.

## Checks that need no separately supplied inputs

```sh
python v5/verify.py
python v5/software4/run_checks.py --demo
python v5/software4/orders/tiny_check.py tiny_v5
python v5/cost_check.py
```

The verifier checks stored results against the display files. The small-case test enumerates 156,096 paired assignments in 101,301 configurations and checks both endpoints. Compare its output with [the expected counts](software4/orders/tiny_check.csv). The cost test checks both extrema in 1,500 seeded configurations using all 12,496 feasible assignments within them. These are implementation tests. They supply no observed retrieval costs.

## Rebuild Figure 4

Install the pinned requirements in a fresh virtual environment. The figure can be regenerated from the included analytical results.

```sh
python -m pip install -r v5/requirements.txt
python v5/figure4/render_figure_4.py --build-from v5/software4/orders --out figures_v5
```

The script writes the plotting CSV, vector PDF and 450 dpi PNG. The CSV must agree with [Figure_4.csv](source_data/Figure_4.csv). Fonts or rendering libraries can affect the graphic files. [Reference hashes](FIGURE4_SHA256SUMS.txt) identify the study environment’s output.

## Numerical replay with the study inputs

Use the same environment. Point `--inputs` at a directory containing the original seven ZIPs for Supplementary Data 1 (Parts A and B), Data 2 and 3, and Software 1–3. Keep their original names and bytes. The [input manifest](software4/INPUT_SHA256SUMS.txt) also lists an eighth input, the baseline Source Data ZIP already provided inside Software 4. The `archives` directory of the full study package can be used directly.

```sh
python v5/verify.py --inputs /path/to/archives --replay replay_v5
```

The command verifies input hashes, stages copies in a new directory, reruns the eleven core outputs and the two extensions for Supplementary Tables 10b and 10c, compares all 24 display CSVs, rebuilds Figure 4 and runs [an independent check](verify_paired_v5.py) of the order bounds. The latter reads the linked records and computes the earliest feasible discrepancy for each candidate witness. Use the command below to repeat just that check on the staged results.

```sh
python v5/verify_paired_v5.py replay_v5/inputs --replay replay_v5/results
```

The separate historical restoration procedure is documented in the [earlier repository guide](https://github.com/thinkpa81/NC/blob/32f5e5a12da6a881ca28a3ee6a038f2aa691c645/README.md). The v5 commands above require no R script. Source restrictions and archival details are recorded in [SOURCES.md](../SOURCES.md).
