Supplementary Fig. 1. Discovery and certain agreement at every switching fraction

Run the following command in the extracted folder.

    python render_supplementary_figure_1.py --out figures

The script reads Supplementary_Figure_1.csv beside the script by default.
To use a separate copy of the same CSV, supply the input path explicitly.

    python render_supplementary_figure_1.py Supplementary_Figure_1.csv --out figures

The two outputs are Supplementary_Figure_1.pdf (vector paths and embedded
TrueType text) and Supplementary_Figure_1.png (600 dpi). Drawing needs no
network access. The tested environment used Python 3.12.16, matplotlib
3.10.8 and PyMuPDF 1.26.6. Matplotlib provides DejaVu Sans.

The input is the corresponding file in Source Data. It is byte-identical
to reference/stopping/switch_sweep.csv in Supplementary Data 3.
SHA-256 of the input
baa5065b94a14cbb992684f494ac26519c025c45a33876af18f1fdb28cf1c163

For each roster, places is the denominator N and distance_prefix counts
the records opened in the initial threshold-distance phase. The curves
plot D/N (last physical discovery, solid orange) and C/N (certain
agreement, dashed blue) against distance_prefix/N. Each schedule uses
the next complete batch when a requested fraction lies between attainable
prefixes. The dotted line and open circles mark the first complete prefix
at or above 10%. Where endpoints agree, the blue dashed line and its open
circle are drawn over the orange series. I records when all issued labels
are identified. H records when each group's unread source labels belong
to at most one class. Both provide checks on the plotted C values.

Panel   Source                       N   Prefixes   10% prefix      D       C
a       EU cohesion regions        236        237           24     23      76
b       US FY2022 early          3,132      3,131          314     36     584
c       US FY2022 later          3,132      3,127          314  2,670   2,670
d       US FY2016 rounded        3,066      3,066          307  3,066   3,066

The script checks prefix uniqueness, row counts, endpoints, roster sizes
and the identities C = max(D, I) = max(D, H) at all 9,561 switch points.
The two FY2022 screens share the same issued roster. Vertical-axis values
are fractions of a finite roster. They have no sampling error bars.
