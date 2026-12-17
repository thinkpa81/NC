# Sharp comparisons before inspecting any named record

## Running the checks

Keep `possible_order_gains.py`, `tiny_check.py` and `compare_orders.py` in one directory. The programs use the Python 3.10+ standard library. Run the following from that directory, pointing `DATA_DIRECTORY` at the directory that holds the original Supplementary Data 1 Part B, 2 and 3 ZIP files.

```sh
python possible_order_gains.py DATA_DIRECTORY output
python tiny_check.py output
```

The first command assembles each frame using the same input parser as the inspection-order analysis. It derives counts from the issued labels, masks individual outcomes and calculates the extrema. A separate comparison then places the realised difference against the extrema. The second command needs no data files and independently evaluates every compatible assignment in small synthetic cases.

## Information available to the reviewer

Fix named records, their groups, source classifications, exact reference counts in every group and two complete orders A and B. Each order uses only information available before opening. Count inspections through the end of the entire batch with the same full priority key. Every allocation of the reference slots within its own group is permissible. Additional linkage, monotonicity or score restrictions change the feasible set.

D is the batch end of the last physical discrepancy, or zero if none. I is the first endpoint at which all reference labels are determined. H is the first endpoint at which the unread source labels in each group occupy at most one category. C is the first endpoint where all compatible assignments agree with the source on every unread record. For any realised assignment, C = max(D, H) = max(D, I). After D any group with two different source labels among unread records permits a swap. Once each remaining group has at most one source label, no such swap can change an unread label.

M delays a largest source class of each group to the end, with the lower category code breaking a tie. It orders nonmodal records by threshold distance and then the delayed records by distance. T inspects the first tenth by distance, rounded up through ties, before fixing and delaying one largest residual class per group. M minimises H because the unread records in a homogeneous group can number at most the size of its largest initial category. M attains this lower bound on openings when the nonmodal tier ends. It follows that T certifies earlier exactly when D under M exceeds both D and H under T. This last criterion uses realised discrepancies.

## Ex ante calculation

For every complete A prefix of size t, including zero, subtract the source counts of the A-unread records from the known reference counts. Call the residual slot counts q. Keep the prefix if t is at least H under A and every q is nonnegative. These conditions are necessary and sufficient for C under A to be at most t for some admissible reference list. Indeed, the unread records can be assigned their source labels and the remaining slots can be distributed within each group over its opened records.

Among names opened by A at t that could receive a different label from a positive q in the same group, let P(t) be the largest batch-end position in B. Set P(t) to zero when there are no such names. Each named discrepancy must be of this kind if A certifies by t. Assigning the alternative slot to a witness name at P(t) and distributing the residual slots arbitrarily achieves that last-discovery position in B.

The largest possible advantage of A, measured by C under B minus C under A, equals

```
max over retained t of [ max(H under B, P(t)) − t ].
```

For the upper bound evaluate the expression at the realised C under A. Conversely, for any retained prefix, the construction attains C under B equal to max(H under B, P(t)) and C under A at most t. At an optimal prefix equality must hold. The code constructs the complete witness for each extremum and checks its group counts and both sets of endpoints. Exchanging A and B and reversing the sign gives the other extremum. Between the endpoints some integer differences can be unattainable. The extrema have no probability interpretation.

## Reading the output

* `feasible_gains.csv` reports the smallest and largest attainable values of C under T minus C under M for each frame. Negative values favour T. A blank earliest-win field means that no compatible reference list gives that order a strict win. Minimum C for each single order can refer to a different list. Subtracting single-order minima generally gives a different answer from optimising their paired difference.
* `feasible_witnesses.csv` records one attaining construction per extremum. For the minimum, A is T and B is M, so the reported maximum gain is the negative of the paired minimum. For the maximum, A is M and B is T. The item and alternative label identify the witness at the latest possible B discrepancy. They are blank if no discrepancy is possible at the selected prefix. The deterministic witness function reconstructs all other assignments in identifier order. These allocations illustrate compatibility with the counts. They do not describe actual decisions.
* `tiny_check.csv` counts synthetic tests over every binary source and target array of lengths 1–4 and every ternary pair of lengths 1–3. For names in distance order, the enumeration includes every group partition up to group renaming, each possible adjacent tie pattern and every complete distance prefix, including zero and the entire list. A situation fixes source labels, group partition, tie pattern, switch prefix and reference margins. An assignment further fixes individual target labels. T here denotes the selected switch, with the ordinary tenth counted in its own column. Configurations are repeated by design when two switches induce the same order.

The direct checks cover 101,301 situations and 156,096 paired assignment comparisons. Of these comparisons, 120,428 include distance ties and 8,960 have identical source and target lists. The program compares 202,602 directional maxima and their attaining witnesses with literal enumeration. The same tests check earliest wins and minimum C. These counts quantify computational coverage, not empirical frequencies.

## Worked example

In one group, order eleven records by distinct distances. The source labels in order are 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0. The reference labels differ only at record 2, where the reference is 1. M opens the five ones and then records 1 and 2. Its last discrepancy is at 7, source homogeneity at 5 and certification at 7. T opens records 1 and 2, so ones become the residual mode. It next opens the four remaining zeros. Last discovery occurs at 2 and certification at 6. This example is verified separately from the small-case totals.
