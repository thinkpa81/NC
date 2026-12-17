Fixed-order comparisons

Run from an unpacked copy of this directory with Python 3.10 or later.
No external packages, web access or extraction of the input ZIPs are required.

    python compare_orders.py /path/to/data ./replay

The data directory must contain one ZIP each for Supplementary Data 1 Part B,
Supplementary Data 2 and Supplementary Data 3, with the supplied filenames.
The two output CSVs should reproduce those supplied here byte for byte.
The script checks the linked records and ordering calculations. It does not
re-extract documents, re-link names or validate the administrative decisions.

Reading the outputs

order_endpoints.csv reports the number of files opened through the last
physical discrepancy (D, zero if there is none), first identification of
all remaining issued labels (I), first certain agreement of all unread
records (C), and first within-group homogeneity of the unread statistical
labels (H). H_min is the least possible H over free individual orders.
It equals the sum over groups of group size minus largest statistical
category size. The mode-last rule attains this lower bound by placing
each group's modal category in the final tier. The rule need not minimise C.

The reconstruction, exact distances and groups determine each order.
No issued label is used to rank a record. Tied priorities finish together.
The 10% columns count openings and actual discrepancies found at the first
complete batch reaching a tenth of the roster in each scheduled order.
For comparison the same schedule is followed through that budget even if
agreement would already have been certain. No further discrepancy can
occur after certification. The figures describe these retrospective
rosters, not the probability of detecting an error on a new roster.

order_contrasts.csv subtracts each comparator from the two-stage order.
Negative differences in D, I, C or H indicate earlier milestones.
Positive differences in found_at_10pct indicate more early discoveries.

Panel definitions

anchor covers Europe and two editions of the same FY2022 US roster.
additional contains the ten whole-county comparisons outside FY2022.
The screen uses two-decimal half-up rates for FY2016, FY2017 and FY2023
through FY2026, and exact rates for FY2018 through FY2021. All rankings
use unrounded distances. precision repeats each of the ten comparisons
under the other rounding convention. balance_sensitivity is the separate
exploratory comparison for FY2017 through FY2021 on the linked panel
with explicit balance entries also counted, using exact rates. These
panels contain related or repeated observations, not independent trials.

Checks

The program reads one record per place from the distance ledgers for Europe,
FY2016 and FY2022. It ignores their recorded positions. For the remaining
years it computes rates from linked integer counts and reads the issued
indicators in the early and late panels of Supplementary Data 3.
It recomputes the three orders, tracking residual supports at every batch.
Within-group assignments are unrestricted given exact category totals.
Thus a nonempty group certifies precisely when the union of its two
residual supports is a singleton. All 84 schedules are checked against
the archived sizes, discrepancy counts, D, I and C. Further checks use
C = max(D,I) = max(D,H). With M denoting immediate modal deferral and
T the two-stage order, H_M <= H_T. Hence C_T < C_M holds precisely when
D_M > max(D_T,H_T). This is a retrospective diagnostic, since D is hidden.
