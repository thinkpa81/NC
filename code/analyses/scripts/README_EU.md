# European eligibility and US revision checks

Run the following from this software directory, using the locations of Supplementary Data 1 and Supplementary Software 1 in the submission. The underlying reader in Software 1 requires its documented dependencies, including the PDF and spreadsheet readers.

```sh
python check_policy_exposure.py --data /path/to/03_NC_Supplementary_Data_1_261119_v3.zip --software /path/to/04_NC_Supplementary_Software_1_261119_v3.zip --out results
python rd_design_sensitivity.py --eu results/eu_policy_exposure_by_id.csv --out results/rd_bandwidth_composition.csv
python plot_exposure_figure.py --eu results/eu_policy_exposure_by_id.csv --out figures
```

For the Figure 1 source CSV alone, add `--data-only` to the last command. Rendering the vector PDF and high-resolution PNG requires Matplotlib.

| Output | Interpretation |
|---|---|
| `eu_policy_exposure_by_id.csv` | One row per region with comparable geography. The July 2019 and February 2026 scores are aggregate GDP per person in purchasing power standards relative to the same edition's EU27 score of 100. Numerators and denominators are retained as exact fractions. Categories 1, 2 and 3 denote less developed, transition and more developed. |
| `eu_boundary_band_checks.csv` | Binary classification at the specified boundary within five- and ten-point windows formed on each score edition. False inclusion denotes reconstruction as less developed at 75, or as more developed at 100, for a region outside that issued category. |
| `rd_bandwidth_composition.csv` | Twenty-eight rows for two cutoffs, seven half-widths and two score vintages. The overlap, entry and exit columns always compare July 2019 with February 2026. Side-specific proportions summarise issued categories within a finite window. |
| `us_benchmark_minimum_checks.csv` | Five cohort-specific minima for the February–August 2025 revision interval, independently obtained by moving a cutoff through each state's ordered February rates. |
| `us_fy2022_revision_population.csv` | The 133 FY2022 counties that crossed the 7.03% cutoff between the early and latest screens, with 2019 resident counts. |
| `Figure_1.csv` | Panels a and b provide the displayed real regional observations. Panel c gives the two illustrative ordering paths, the physical opening number (zero before inspection), the region's issued label (1 eligible, 0 ineligible), the compatible completions and remaining discrepancies. Empty cells designate fields unused in that panel. |
