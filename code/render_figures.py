"""Render the first two manuscript figures from the deposited display data.

Usage:
    python render_figures.py /path/to/03a_NC_Source_Data_261202_v3.zip --out Figures

Reads only Figure_1.csv and Figure_2.csv. Both files are checked against the
release hashes before plotting. Output is a single-page vector PDF (TrueType
text) and a corresponding 450 dpi PNG for each figure. The PNG is for embedding
in the manuscript. Use the PDFs as individual artwork files.

Tested with Python 3.12, matplotlib 3.10.8 and PyMuPDF 1.26.6.
"""
from argparse import ArgumentParser
from collections import Counter
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

import matplotlib as mpl
mpl.use("Agg")
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import pymupdf


HASH = {
    1: "80a82450229e0a0c931295745eff75374322cdeeb7307f7544f38bcecf98ad40",
    2: "3d04f7efed70d895d4e4db5a2fae3021bd7a2ddebb4c7dc3af2881fd97fb9a6e",
}
W = 179 / 25.4 * 72
TEXT, MUTED, RULE = "#17232a", "#53636b", "#becace"
BLUE, ORANGE = "#245d77", "#aa562b"
TEAL = "#00766b"


def records(source, number):
    data = source.read(f"Figure_{number}.csv")
    if hashlib.sha256(data).hexdigest() != HASH[number]:
        raise ValueError(f"Figure_{number}.csv does not match the source release")
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


class Canvas:
    """All panel coordinates and dimensions are in typographic points."""
    def __init__(self, height):
        self.height = height
        self.fig = Figure(figsize=(W / 72, height / 72), facecolor="white")
        self.plane = self.fig.add_axes((0, 0, 1, 1), frameon=False)
        self.plane.set_xlim(0, W)
        self.plane.set_ylim(height, 0)
        self.plane.axis("off")

    def label(self, x, y, s, size=7.4, colour=TEXT, bold=False, align="left", **other):
        self.plane.text(x, y, str(s), ha=align, va="center", color=colour,
                        fontsize=size, fontweight="bold" if bold else "normal", **other)

    def rect(self, x, y, width, height, fill):
        self.plane.add_patch(Rectangle((x, y), width, height, facecolor=fill, linewidth=0))

    def line(self, x0, y0, x1, y1, color=RULE, width=0.7, **kw):
        self.plane.add_line(Line2D((x0, x1), (y0, y1), color=color, lw=max(width, 1.01),
                                   solid_capstyle="butt", **kw))

    def point(self, x, y, color, hollow=False, size=5.2):
        self.plane.plot([x], [y], marker="o", ms=size, mfc="white" if hollow else color,
                        mec=color, mew=1.05 if hollow else 1.01, linestyle="none", zorder=5)

    def save(self, out, number, title):
        path = out / f"Figure_{number}.pdf"
        self.fig.savefig(path, format="pdf", metadata={
            "Title": title, "CreationDate": None, "ModDate": None,
            "Creator": "Matplotlib", "Producer": "Matplotlib PDF backend",
        })
        with pymupdf.open(path) as doc:
            page = doc[0]
            assert len(doc) == 1 and not page.get_images()
            assert min(d["width"] for d in page.get_drawings() if d["color"]) >= 1.0
            assert page.get_fonts() and all(r[1] == "ttf" for r in page.get_fonts())
            assert abs(page.rect.width - W) < .001
            assert all(.1 < x0 and x1 < W and y0 > .1 and y1 < self.height
                       for x0, y0, x1, y1, *_ in page.get_text("words"))
            pix = page.get_pixmap(dpi=450, alpha=False)
            pix.save(path.with_suffix(".png"))


def first(rows, out):
    # Bar lengths are counts of regions in each legally assigned category.
    cat = {"1": "Less developed", "2": "Transition"}
    early = [r for r in rows if r["panel"] == "a"]
    changes = [r for r in rows if r["panel"] == "b"]
    counts = Counter((r["official_label"], r["reconstructed_label"]) for r in early)
    assert counts == {("1", "1"): 12, ("1", "2"): 1, ("2", "1"): 4, ("2", "2"): 11}
    assert {r["region"] for r in changes} == {
        r["region"] for r in early if r["official_label"] != r["reconstructed_label"]}
    assert all(abs(float(r["feb2026_score"]) - 75) <= 5 for r in early)
    c = Canvas(378.57196)
    for x0, x, y, letter, title in (
        (7.61, 24.86, 15.6, "a", "Eligibility near the 75% boundary"),
        (260.8, 279.07, 15.6, "b", "The five discordant regions"),
        (7.61, 24.86, 203, "c", "Two inspection orders on the same eight-region roster"),
    ):
        c.label(x0, y, letter, 12, bold=True)
        c.label(x, y, title, 9.4, bold=True)
    # Matching or differing classifications are defined relative to 2021.
    x0, scale = 81, 10.4
    c.label(11.4, 42.6, "Issued in 2021", 7.3, bold=True)
    for x, title, colour in ((x0, "Agreement", BLUE), (157, "Disagreement", ORANGE)):
        c.rect(x, 39, 7.3, 7.3, colour)
        c.label(x + 11.2, 42.6, title, 7.15)
    for tick in (0, 5, 10, 15):
        x = x0 + scale * tick
        c.line(x, 56, x, 129, "#d5e0e2", .65, zorder=0.1)
        c.label(x, 136, tick, 7.2, MUTED, align="center")
    for k, cy in (("1", 73), ("2", 110)):
        c.label(11.4, cy, cat[k], 7.4)
        x = x0
        for target, fill in ((k, BLUE), ("2" if k == "1" else "1", ORANGE)):
            count = counts[k, target]
            c.rect(x, cy - 10.7, count * scale, 21.4, fill)
            c.label(x + count * scale / 2, cy, count, 8.4, "white", True, "center")
            x += scale * count
    c.line(x0, 127, x0 + 15 * scale, 127)
    c.label(x0 + 7.5 * scale, 148, "Number of regions", 7.1, align="center")
    c.label(11.4, 163, "28 regions within five index points of 75 in 2026", 7.1, MUTED)

    # Paired observations from the two accounts use one common index scale.
    def index_x(score):
        return 309.51 + (float(score) - 72) * 25.515
    c.point(316.45, 42.7, TEXT, hollow=True)
    c.label(325.54, 42.7, "July 2019", 7.0)
    c.point(372.14, 42.7, ORANGE)
    c.label(381.24, 42.7, "February 2026", 7.0)
    c.line(index_x(75), 53.4, index_x(75), 142.34, "#697c83", .95, ls=(0, (3.2, 2.1)))
    for j, row in enumerate(changes):
        y = 63.64 + 17.11 * j
        x_a, x_b = index_x(row["july2019_score"]), index_x(row["feb2026_score"])
        c.label(304.54, y, row["region"], 7.5, MUTED, align="right")
        c.line(x_a, y, x_b, y, "#7d8c91", 1.35)
        c.point(x_a, y, TEXT, hollow=True)
        c.point(x_b, y, ORANGE)
    c.line(309.51, 142.34, 488.12, 142.34)
    for tick in (72, 74, 75, 76, 78):
        x = index_x(tick)
        c.line(x, 142.34, x, 145, MUTED)
        c.label(x, 150.6, tick, 7.4, MUTED, align="center")
    c.label(398.7, 161.2, "GDP per person in PPS (EU27 = 100)", 7.1, align="center")

    # The two timelines share the same geometric spacing and label convention.
    c.line(7.61, 185.88, 499.79, 185.88, RULE, .8)
    c.label(24.86, 216.5,
            "One eligible region per country. A1 and B1 are officially eligible. The screen lists only B1.",
            7.5, MUTED)
    c.label(20.71, 244.3, "Opening", 7.3, MUTED)
    for j in range(8):
        c.label(115.3 + j * 49.79, 244.3, j + 1, 7.7, MUTED, align="center")
    for order in (1, 2):
        entries = sorted((r for r in rows if r["panel"] == "c" and int(r["order"]) == order
                          and int(r["opening"]) > 0), key=lambda r: int(r["opening"]))
        assert [int(r["opening"]) for r in entries] == list(range(1, 9))
        y = 271.96 + (order - 1) * 45.51
        c.label(20.71, y, f"Order {order}", 8, bold=True)
        for j, row in enumerate(entries):
            x = 115.3 + j * 49.79
            differs = row["official_label"] != row["reconstructed_label"]
            c.rect(x - 22.405, y - 11.055, 44.81, 22.11, "#f9e3d1" if differs else "#eef2f3")
            c.label(x, y, row["region"], 8.4, "#a44912" if differs else TEXT, align="center")
            if row["milestone"]:
                c.label(x, y + 19, row["milestone"], 7.6, TEAL, True, "center")
    for x, legend in [(24.86, "D  Last discrepancy opened"),
                      (185.2, "I  All issued labels identified"),
                      (345.03, "C  All unopened labels agree")]:
        c.label(x, 363.6, legend, 7.3)
    c.save(out, 1, "Reconstructed policy exposure and the records needed for verification")


def second(rows, out):
    # The state-update counts previously tabulated in panel a now appear in
    # the manuscript legend. Verify that the two sequences agree with the plot.
    primary = sorted((r for r in rows if r["panel"] == "a"), key=lambda r: int(r["fy"]))
    years = [int(r["fy"]) for r in primary]
    assert years == [2018, 2019, 2020, 2021, 2022]
    assert [int(r["published_fixed"]) for r in primary] == [30, 15, 11, 8, 17]
    assert [int(r["published_new"]) for r in primary] == [15, 12, 7, 12, 13]
    for r in primary:
        assert int(r["initial"]) - int(r["published_fixed"]) + int(r["published_new"]) == int(r["published_remaining"])
    intervals = {(int(r["fy"]), r["interval"]): int(r["minimum"])
                 for r in rows if r["panel"] == "b"}
    assert len(intervals) == 20
    assert [intervals[y, "benchmark"] for y in years] == [66, 128, 73, 49, 82]
    h = 330.55698
    c = Canvas(h)
    ink, spine = "#163640", "#859698"
    axes = []
    for x, right, letter, title, label, ymax, yticks in (
        (36.85, 226.46, "a", "Early to latest county files", "County disagreements", 198, range(0, 176, 25)),
        (266.5, 501.51, "b", "Four successive revision intervals", "Minimum county disagreements", 145, range(0, 141, 20))
    ):
        bottom, top = 245.5, 22.5
        c.label(x, 9.5, letter, 9.3, ink, True)
        c.label(x + 13.2, 9.5, title, 8.2, ink, True)
        ax = c.fig.add_axes((x / W, (h - bottom) / h, (right - x) / W, (bottom - top) / h))
        ax.spines[["top", "right"]].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_linewidth(1.01)
            ax.spines[side].set_color(spine)
        ax.tick_params(labelsize=7.25, colors=ink, length=2.8, width=1.01)
        ax.set_yticks(list(yticks))
        ax.set_ylim(0, ymax)
        ax.set_xticks(years, labels=[str(y) for y in years])
        margin = .20 if letter == "a" else .61
        ax.set_xlim(years[0] - margin, years[-1] + margin)
        ax.grid(axis="y", color="#d6e2e4", linewidth=1.01)
        ax.set_axisbelow(True)
        ax.set_ylabel(label, color=ink, fontsize=7.45, labelpad=3.5)
        ax.set_xlabel("Fiscal year", color=ink, fontsize=7.45, labelpad=4.2)
        axes.append(ax)
    a, b = axes
    for key, label, colour, marker in (
        ("initial", "Initial", "#5d686a", "o"),
        ("published_remaining", "Published state update", ORANGE, "s"),
        ("minimum", "Best attainable", "#137861", "D")
    ):
        a.plot(years, [int(r[key]) for r in primary], label=label, lw=1.3, marker=marker,
               ms=3.9, color=colour, markeredgewidth=1.01)
    for j, (key, label, colour) in enumerate((
        ("first", "Early to next annual", "#668baf"),
        ("pre", "Next annual to Feb 2025", "#99b7b8"),
        ("benchmark", "Feb to Aug 2025 benchmark", ORANGE),
        ("post", "Aug 2025 to latest", "#40566b")
    )):
        xs = [y + (j - 1.5) * .195 for y in years]
        heights = [intervals[y, key] for y in years]
        b.bar(xs, heights, width=.17, label=label, color=colour, linewidth=0)
        for x, value in zip(xs, heights):
            if not value:
                b.plot([x - .055, x + .055], [0, 0], color=colour, lw=1.35, zorder=4,
                       clip_on=False, solid_capstyle="butt")
            elif key == "benchmark":
                b.text(x, value + 2.4, str(value), fontsize=7.2, color=ink, ha="center", va="bottom")
    for ax in axes:
        ax.legend(loc="upper center", bbox_to_anchor=(.50, -.166), fontsize=7.1,
                  labelcolor=ink, frameon=False, handlelength=2.1, borderaxespad=0,
                  borderpad=0, labelspacing=.49)
    c.save(out, 2, "County disagreements that remain after corrections within states")


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("source_data_zip", type=Path)
    args.add_argument("--out", type=Path, default=Path("."))
    opts = args.parse_args()
    opts.out.mkdir(parents=True, exist_ok=True)
    mpl.rcdefaults()
    mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "pdf.use14corefonts": False, "text.usetex": False,
                         "path.simplify": False, "axes.unicode_minus": True})
    with ZipFile(opts.source_data_zip) as source_data:
        first(records(source_data, 1), opts.out)
        second(records(source_data, 2), opts.out)
