# Recovering historical policy eligibility from revised regional statistics

Soonho Jang and Eung-Kyo Suh

This repository contains the study's analysis scripts, a worked example and the data underlying the figures and tables. We compare reconstructed categories with historical European Union funding decisions and United States county designations. The results concern agreement with published decisions and checks of historical records.

## Inspect the results without downloading external data

Run these commands from the repository root with Python 3.12. They use the standard library.

```sh
python code/analyses/scripts/demo_roster.py
python check_tables.py
```

The eight-region example reports the last discovery of a discrepancy (D), identification of all remaining labels (I) and certification of agreement among unchecked records (C). The two orders give (2, 5, 5) and (8, 4, 8).

The table check verifies the Source Data archive and calculates comparisons from Table 2 and Supplementary Tables 14, 15, 19 and 42. For the latest fiscal year 2022 estimates, switching from distance order to the two-stage order changes D by +25 and C by −421 checks. Both orders use the same statistical edition. Performance varies across historical rosters, metrics and panels.

## Recreate Figures 1 and 2

The [figure script](code/render_figures.py) reads the two corresponding CSV files directly from Source Data. It checks their SHA-256 hashes and writes one vector PDF and one 450 dpi PNG for each figure. The PDFs contain editable text. The script requires no external data downloads.

From the repository root, run these commands in a Python 3.12 environment.

```sh
python -m pip install -r requirements.txt
python code/render_figures.py source_data/03a_NC_Source_Data_261202_v3.zip --out Figures
```

Panel 1a uses stacked bars to compare the published and reconstructed categories. The labels in panel 2a are explained in the manuscript legend. The numerical analysis and all 57 Source Data files are unchanged from [the analysis release](https://github.com/thinkpa81/NC/tree/7d3c145d97c8e05dd576e9918778b3ee317e451f).

## Files

| Path | Purpose |
| --- | --- |
| [Source Data](source_data/03a_NC_Source_Data_261202_v3.zip) | 57 original CSV files for 3 figures and 2 tables in the article and 10 figures and 42 tables in the supplement |
| [tables](tables/) | Selected display data and two analysis summaries for browsing |
| [code](code/) | Study launchers, ordering routines, example and supplementary analyses |
| [SOURCES.md](SOURCES.md) | Source editions, historical geography, licences and protocol status |
| [RELEASE_SHA256SUMS.txt](RELEASE_SHA256SUMS.txt) | Checksums of the nine original reference archives, including the Source Data file |
| [CITATION.cff](CITATION.cff) | Credit for the authors' software |

## Full numerical reproduction with the study materials

The complete historical replay additionally uses Supplementary Data 1–3 and Supplementary Software 1–3 supplied separately with the manuscript. This public repository omits the full raw third-party collections and the editorial files. The display checks above work on a fresh clone.

For the journal review package, keep the eight data and software ZIP files together and extract the reviewer kit into an immediate subdirectory. In that directory, follow `00_START_HERE.txt`. Run `python restore_review.py --download-source` or, for offline use, `python restore_review.py --source /path/to/county_unemploy.R`. The helper checks the hash of [Benjamin Skinner’s original extraction script](https://github.com/btskinner/county_unemploy/blob/2af5ec5892e688ca2af049a5e4e380efa2d0b0c5/county_unemploy.R) without executing it. This restores the original archive names and verifies the files. Use the resulting `assets` directory in the commands below. A user with the original six archives may instead place them directly in a local `assets` directory.

Use a fresh Python 3.12 environment with the pinned dependencies. The study was tested with Python 3.12.16. Each output directory must be new.

```sh
python -m pip install -r requirements.txt
python reproduce.py --assets /path/to/assets --out replay_results
python reproduce.py --assets /path/to/assets --out replay_full --full
```

Both commands check the six required archives before analysis. The separate `--verify-only` option expects the full nine-archive reference collection, including the two additional original-workbook collections (13a and 13b). Neither collection is required to run the numerical analyses. The internal dates and identifiers in archived filenames refer to the original analysis versions.

The MIT licence covers the authors' software. Source materials retain their providers' terms. Cite the specific Git commit used when reporting a reproduction.
