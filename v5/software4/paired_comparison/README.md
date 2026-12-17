# Separate ranges and same-list comparisons

Run this additional check from the root of the extracted Supplementary Software 4 archive. Place the intact Supplementary Data 1 Part B, 2 and 3 ZIPs in its parent directory, as in the main reproduction instructions. Use Python 3.12 with the standard library. Choose a new output directory.

```sh
python paired_comparison/compare_bounds.py .. paired_replay
```

The first argument selects the input directory and the second selects the output directory. The program writes `paired_replay/separate_and_paired.csv`, checks it against the supplied CSV, and refuses to overwrite an existing file. It reuses `orders/compare_orders.py` for input and scheduling. It reads the same-list endpoints in `orders/feasible_gains.csv`. Recompute those endpoints with the main runner or `orders/possible_order_gains.py`. The separate calculation below does not use the paired optimiser. Individual reference labels enter only through the group counts.

## Calculation

For each order, the earliest possible certification occurs with the largest unread suffix satisfying two conditions. Within each group its reconstructed labels must all agree, and that group must have enough reference slots of the required class to supply them. Once either condition fails, adding earlier batches cannot restore it. The algorithm builds this suffix backwards, assigns the reconstructed labels to all its members, and fills the opened positions from the unused slots within each group.

The latest possible certification is the larger of the first prefix leaving homogeneous reconstructed labels in every group (H) and the last batch containing a name that can take a different label under its group's full counts. Use zero if no such name exists. Assign one such name an alternative label and distribute the remaining slots within groups. The program checks the margins of each construction and recovers certification directly from the residual source and target classes. It tests two endpoints for each of two orders in each of 13 comparisons, for 52 constructions. These are extremal scenarios, not sampled or recovered decisions.

## Columns and interpretation

M defers the modal reconstructed class from the outset. T first checks the nearest tenth through ties, then defers each remaining modal class. All checks are counted through complete batches. The four columns from `min_C_M` to `max_C_T` give the separate extrema. The next two columns subtract the minimum for M from the maximum for T for the upper bound and the maximum for M from the minimum for T for the lower bound. These calculations allow different reference lists for the two orders.

The paired columns bound T minus M on the **same** list. Negative values favour T and positive values favour M. Endpoints alone do not establish that every intermediate value is attainable. The separate bounds straddle zero in all 13 comparisons. The paired bounds show one universal tie, six cases where M never finishes later, one where T never finishes later, and five where either can finish first. The comparisons include repeated rosters and are descriptive.
