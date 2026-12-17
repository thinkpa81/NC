# Financing sensitivities and state adjustments

Run `python check_policy.py PATH_TO_PART_B --output policy_checks.json` from a new working directory containing a copy of the script. The top-level runner handles this automatically. The policy script requires lxml and openpyxl. The argument can name the intact Supplementary Data 1 Part B ZIP or the directory holding that ZIP. Use Python with assertions enabled.

## Spanish plans and awards

The regional comparison reads `published_results/policy/outputs/eu_regions.csv` from Part B. It checks the labels for Spain's 19 regions under the two boundaries. The legal and reconstructed categories differ in Aragón (ES24), Illes Balears (ES53) and Canarias (ES70).

For the January 2026 integrated urban plans (EDIL), two archived transcriptions of one decision agree at plan level. The script checks printed rates, project status and whole-euro rounding for the selected plans in Aragón and Illes Balears. It multiplies each region's fixed public investment by the difference between the exchanged rate and the published rate. These estimates compare indicative contributions under a hypothetical exchange. They do not measure actual payments or changes in investment.

For the separate 2024 ÉFESO training awards, the code reads the 2023 rate schedule and the published awards from the Spanish Official State Gazette files. It maps beneficiaries to regions with the archived provincial and municipal directories from the Spanish National Statistics Institute (INE). Explicit mappings identify names embedded in longer agency titles. Regional category resolves the two municipalities named Torrent. Each of the 45 original awards enters once. No original award was located in the three regions with a changed rate. Repricing this fixed set of projects at fixed cost therefore changes the total by zero euros.

## US county screens

The input folder in Part B is `published_results/audit_v13/results/`. The program recomputes county unemployment rates from integer counts and calculates a change in each state's published rate over the same reference years. It applies that shift to each county in the state and counts discrepancies resolved, introduced and remaining. A second calculation minimises errors over all possible common additive shifts within each state by testing each cut between complete tied groups. The program verifies a corresponding set of disjoint conflicting pairs in `stage_certificates.csv` for every state.

The 30 rows in `US_county_screens` cover five overlapping fiscal cohorts. For the primary frame, `first` compares early and next annual inputs and `whole` compares early and latest inputs. For the common frame, `first`, `pre`, `benchmark` and `post` span successive intervals from the early edition through the next, February 2025, August 2025 and the latest edition. The minimum disagreements of 66, 128, 73, 49 and 82 apply to the February–August 2025 comparison. The primary early-to-latest values are 70, 131, 74, 48 and 81. The comparisons use statistical screens at a fixed cutoff. They do not establish administrative mistakes.
