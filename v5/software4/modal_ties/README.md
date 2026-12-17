# Sensitivity to the category chosen when modal frequencies tie

From the root of the extracted Supplementary Software 4 archive, use Python 3.12 with the standard library. The parent directory must contain the original intact ZIPs for Supplementary Data 1 Part B, 2 and 3. Choose a fresh output directory.

```sh
python modal_ties/check_ties.py .. replay/modal_ties
```

The script writes `replay/modal_ties/modal_ties.csv`, compares it with the supplied reference CSV and refuses to overwrite a previous result. It uses the archived input parser, scheduler and paired extremum construction in `orders/`. It recalculates both limits under both rules and checks the allocations attaining them.

## Scope

M defers a category with maximal reconstructed frequency in each group from the outset. T first opens the nearest tenth, rounded up through complete distance ties, then computes each remaining group's mode. We compare two deterministic resolutions of equal maximal frequencies. The main analysis defers the lowest code. The sensitivity analysis defers the highest code at every modal tie in both orders. Reversing code signs in the scheduling step alone reverses the priority between tied modal categories. Distances, complete distance batches within priority tiers, labels, margins and group definitions are held fixed. The calculation does not choose a tie rule using observed outcomes.

The two rules define different fixed orders wherever tied modal categories are present. The alternate convention is a sensitivity check. It does not cover all possible group-specific tie rules or imply a preferred choice.

## Reading the columns

- `tied_groups_M` and `tied_groups_T` count nonempty groups with at least two equally most frequent categories at the respective deferral decision. A group may contribute to both columns.
- `lower_code` and `higher_code` mark the convention applied to both orders.
- `C_M` and `C_T` count openings to certain agreement for the observed list. The observed difference is C_T minus C_M.
- `paired_lower` and `paired_upper` give the smallest and largest attainable values of that difference when both orders inspect the same list with the fixed group counts. Different lists may attain the two endpoints.

Six of the 13 comparisons contain a modal tie. In these six the paired endpoints change, while only Europe and the later FY2022 comparison change their observed differences. The 13 comparisons include repeated rosters and are descriptive.
