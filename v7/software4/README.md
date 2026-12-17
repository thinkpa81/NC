# Supplementary Software 4

## Verification of classifications under exact group counts

This package independently recomputes inspection milestones from archived linked records, compares two orders over all assignments that preserve the reported counts, and checks how the results change when only a list size is known. It also verifies the financing sensitivities and minimum disagreements after state-level corrections.

The archive includes a small demonstration, executable scripts, expected numerical outputs, a manifest of the original inputs and an unchanged copy of `03a_NC_Source_Data_261202_v3.zip`. That nested ZIP is an input to the historical reproducibility kit and to the comparisons below. The **current Source Data** supplied with the manuscript gives the values indexed to its current displays. The numbering inside the historical input belongs to that archive.

The current `03a_NC_Source_Data_261217_v6.zip` contains 24 CSVs. In the current Supplementary Information, Tables 10, 11 and 12 report the fixed-budget checks, the separate and paired bounds, and the alternative modal tie rule, respectively. Tables 13–16 cover the sampling comparison, restricted score changes, all-period research lists and independent source checks. The current Source Data README maps each display to its input or calculation. Keep the current ZIP separate from the eight historical input ZIPs used below.

## Quick demonstration

Extract Supplementary Software 4 into an empty folder called `checks`. Open a terminal there and run the following command with Python 3.12.

```sh
python run_checks.py --demo
```

The demonstration enumerates all 16 possible assignments of one eligible place per group in an eight-place example. It recomputes the remaining possibilities and the maximum number of discrepancies after each check. No external packages or other downloads are needed.

```text
order,D,I,C
1,2,5,5
2,8,4,8
```

D is the last physical discovery of a discrepancy and is zero if none exists. I is the first time the labels of all unopened places can be inferred. C is the first time every admissible assignment agrees with the reconstructed labels at all unopened places. Only I and C can be checked as the audit proceeds. H is the first time each group's unopened statistical labels are homogeneous or the group is empty. H is computable from the order and the statistical labels alone.

## Reproduce the results

1. Place the intact Supplementary Data 1 (Parts A and B), Supplementary Data 2 and 3, and Supplementary Software 1–3 archives in the parent folder of `checks`. Preserve the filenames listed in `INPUT_SHA256SUMS.txt` and keep one copy of each input in that folder.
2. Copy `03a_NC_Source_Data_261202_v3.zip` from `checks` into its parent folder alongside those seven archives. Keep the original nested ZIP in `checks` for the demonstration. Leave all eight input archives compressed.
3. Use a Python 3.12 environment with assertions enabled. The order and research-list checks use the standard library. The policy check uses lxml, openpyxl and the latter's et-xmlfile dependency. In `checks`, install the pinned versions if needed, then run the package.

```sh
python -m pip install -r requirements.txt
python run_checks.py .. --out replay
```

A separate environment can be created with `python -m venv .venv`. Activate it before installation. Installing dependencies may require internet access. All calculations here run offline, read the supplied data directly, and require no R installation or third-party R script. The three original software archives are checked by digest when present. Their code is not executed by this runner.

Use a new or empty output directory for each run. The runner writes the results to `replay/orders`, `replay/policy` and `replay/research`. It checks the input hashes, compares the computed values with the original archive for 42 sets of inspection milestones, 30 US screen comparisons and two Spanish regions, and verifies all **11 output files** against the packaged reference outputs. A disagreement stops the run. Output comparisons account for operating-system line endings.

### Compare separate and same-list bounds

After the preceding run, execute the following command in `checks` for Supplementary Table 11.

```sh
python paired_comparison/compare_bounds.py .. replay/paired_comparison
```

This additional calculation uses the same inputs. It constructs 52 individual extrema, verifies the same-list bounds against the packaged `orders/feasible_gains.csv` checked by the preceding run, and compares the 13 regenerated rows with `paired_comparison/separate_and_paired.csv`. The two commands produce 11 core results and this twelfth CSV. See `paired_comparison/README.md` for the algorithm and columns. The runtime below refers to the 11 core outputs.

### Check ties between modal categories

For Supplementary Table 12, use the same input directory and run the following command from `checks`.

```sh
python modal_ties/check_ties.py .. replay/modal_ties
```

This sensitivity analysis changes the priority used when multiple reconstructed categories are equally frequent. It preserves the complete batches of equal distance within each phase. See `modal_ties/README.md` for the precise conventions. The three commands together produce the 11 core results, the separate comparison and the tie sensitivity, a total of 13 numerical outputs.

## Analysis guide

| Script | Inputs | Output and interpretation |
| --- | --- | --- |
| `orders/compare_orders.py` | Data 1B, 2, 3 | `order_endpoints.csv` and `order_contrasts.csv` give 84 schedules on 28 related comparisons, including alternative precision and geography. Differences subtract the comparator from the two-stage value. |
| `orders/check_switches.py` | Data 3 | `switch_minima.csv` summarises 9,561 archived switches on four roster and edition combinations. It checks the endpoint identities and finds the switches jointly attaining the smallest D and C within that family. These are hindsight summaries. |
| `orders/possible_order_gains.py` | Data 1B, 2, 3 | `feasible_gains.csv` and `feasible_witnesses.csv` give the lower and upper limits of two-stage C minus immediate modal-last C, plus constructions attaining them. Each comparison fixes the reconstructed labels, groups, counts and both orders. |
| `orders/tiny_check.py` | Generated finite examples | `tiny_check.csv` verifies the stopping conditions, order comparisons and both extrema by direct enumeration on small problems. |
| `policy/check_policy.py` | Data 1B | `policy_checks.json` contains the two Spanish financing scenarios and the US state-shift comparisons. |
| `research/replay_research_lists.py` | Data 1A | Four `research_lists_*.csv` files provide 120 research lists under three orders and 120 matched checks using the total list size alone. |

The individual programs can also be run separately. These commands use the same layout and a new directory named `subsets`.

```sh
python orders/compare_orders.py .. subsets
python orders/check_switches.py .. subsets
python orders/possible_order_gains.py .. subsets
python orders/tiny_check.py subsets
python policy/check_policy.py .. --output subsets/policy_checks.json
python research/replay_research_lists.py ../03_NC_Supplementary_Data_1_Part_A_261213.zip subsets
```

## Interpretation and limits

- The order checks retain the original archive's linked units, source editions, exact distances and complete ties. The new analysis computes bounds conditional on the exact counts before inspecting individual labels. It makes no distributional assumption over feasible assignments. The endpoints describe attainable differences. They do not estimate probabilities or expected gains.
- In the retrospective research lists, later releases supply target labels and exact group counts. These lists cover UK payroll, US income and population, and rainfall in two African study areas. No administrative or drought designation is implied. Each date enters once per comparison. Repeated dates and units across analyses rule out an independent-trial interpretation.
- The Spanish calculations hold investments or selected projects and costs fixed. They quantify sensitivity to rates. They do not estimate payments or policy effects. The US minimum disagreements describe the restriction imposed by common within-state shifts.
- More detail is available in `orders/README.txt`, `orders/ORDER_BOUNDS.md`, `policy/README.md` and `research/README_research_lists.md`. Third-party materials retain their original terms. Source and attribution records accompany Supplementary Data 1–3.

## Measured runtime

On Debian GNU/Linux 13 (x86-64, Intel Xeon Platinum 8573C), CPython 3.12.16 with the pinned packages took 24.44 s for one full run after setup. The order comparison took 3.91 s, the switch summary 0.08 s, the comparison over feasible assignments 3.07 s, finite enumeration 10.91 s, the policy and state checks 1.73 s, and the research lists 4.61 s. Five separate demonstrations took 0.056–0.097 s each including interpreter startup. These measurements describe one environment and exclude downloading and installing dependencies.

## Historical reproduction

For the original full pipeline, extract the separate reviewer kit into a sibling folder of `checks` and follow its `00_START_HERE.txt`. It expects the original eight inputs assembled above. The kit verifies a separately obtained copy of Benjamin Skinner's `county_unemploy.R` without executing it. The new checks run independently of that restoration. The original pipeline predates the order bounds and the new research-list replays in this package. Its earlier title, display numbers and Source Data references describe that historical workflow. In the kit instructions, “Source Data” always means `03a_NC_Source_Data_261202_v3.zip`.
