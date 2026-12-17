"""Plot Supplementary Fig. 1 from complete prefix schedules, using no network access."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
from matplotlib.figure import Figure
import pymupdf

PANELS = (
    ("EU_issued", "EU cohesion regions", 236, 237),
    ("US_issued_FY2022", "US FY2022, early statistics", 3132, 3131),
    ("FY2022_latest", "US FY2022, later statistics", 3132, 3127),
    ("FY2016_rounded", "US FY2016, rounded statistics", 3066, 3066),
)
ORANGE, BLUE, GRAY, GRID = "#b45920", "#224f7f", "#6c6f74", "#e6e9ed"
STEM = "Supplementary_Figure_1"


def schedules(path):
    groups = {key: [] for key, *_ in PANELS}
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        for record in csv.DictReader(source):
            group = record.pop("roster")
            row = {name: int(value) for name, value in record.items()}
            n = row["places"]
            assert all(0 <= row[key] <= n for key in ("distance_prefix", "D", "I", "C", "H"))
            assert row["C"] == max(row["D"], row["I"]) == max(row["D"], row["H"])
            groups[group].append(row)
    for key, _, n, count in PANELS:
        rows = groups[key]
        rows.sort(key=lambda r: r["distance_prefix"])
        prefixes = [r["distance_prefix"] for r in rows]
        assert len(rows) == len(set(prefixes)) == count
        assert all(r["places"] == n for r in rows)
        assert prefixes[0] == 0 and prefixes[-1] == n
    return groups


def plot(groups, out):
    mpl.rcdefaults()
    mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "pdf.use14corefonts": False, "text.usetex": False,
                         "path.simplify": False, "lines.scale_dashes": False})
    # Coordinates share a fixed design grid so the four frames have equal size.
    width, height = 1232, 758
    scale = .36
    fig = Figure(figsize=(width * scale / 72, height * scale / 72), facecolor="white")
    ax = fig.add_axes((0, 0, 1, 1), frameon=False)
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")

    def text(x, y, string, size=7.3, align="center", bold=False, rotation=0):
        ax.text(x, y, string, color="black", ha=align, va="center", fontsize=size,
                rotation=rotation, fontweight="bold" if bold else "normal", zorder=7)

    def line(xs, ys, color, lw=1., style="-", order=1, steps=False):
        ax.plot(xs, ys, color=color, lw=lw, linestyle=style,
                drawstyle="steps-pre" if steps else "default",
                dash_capstyle="butt", solid_capstyle="butt",
                solid_joinstyle="round", dash_joinstyle="round", zorder=order)

    dashed, dotted = (0, (4., 1.8)), (0, (1., 1.8))
    for x, label, color, style in (
        (153, "Last physical discovery (D)", ORANGE, "-"),
        (500, "Certain agreement (C)", BLUE, dashed),
        (804, "Original 10% switch", GRAY, dotted),
    ):
        line([x, x+41], [25, 25], color, 1.25, style)
        text(x+54, 25, label, size=6.85, align="left")

    for i, (key, title, n, _) in enumerate(PANELS):
        rows = groups[key]
        left = 126 + (i % 2) * 560
        top = 92 + (i // 2) * 322
        bottom = top + 233

        def xcoord(value):
            return left + 496 * value / n

        def ycoord(value):
            return top + 226 * (1 - value / n)

        text(left, top-30, "abcd"[i], size=7.9, bold=True, align="left")
        text(left+38, top-30, title, size=7.9, bold=True, align="left")
        for percentage in (0, 25, 50, 75, 100):
            x = xcoord(n * percentage / 100)
            y = ycoord(n * percentage / 100)
            line([left, left+496], [y, y], GRID)
            line([left-8, left], [y, y], "black", order=5)
            line([x, x], [bottom, bottom+8], "black", order=5)
            if i // 2:
                text(x, bottom+25, f"{percentage}%")
            if not i % 2:
                text(left-17, y, f"{percentage}%", align="right")
        line([left, left, left+496], [top-10, bottom, bottom], "black", order=5)
        # Between consecutive attainable prefixes use the next complete batch.
        # At an attainable prefix itself the recorded endpoints are used.
        prefix = [xcoord(r["distance_prefix"]) for r in rows]
        selected = next(r for r in rows if 10*r["distance_prefix"] >= n)
        marker_x = xcoord(selected["distance_prefix"])
        line([marker_x, marker_x], [top-10, bottom], GRAY, style=dotted, order=2)
        for field, color, style, z in (("D", ORANGE, "-", 3), ("C", BLUE, dashed, 4)):
            line(prefix, [ycoord(r[field]) for r in rows], color, 1.08, style, z, steps=True)
            ax.plot(marker_x, ycoord(selected[field]), linestyle="none", marker="o",
                    markersize=3.4, markerfacecolor="white", markeredgecolor=color,
                    markeredgewidth=1., zorder=z+3)

    text(20, 393, "Cumulative openings / roster size", size=7.65, rotation=90)
    text(642, 723, "Initial share inspected in threshold-distance order", size=7.65)
    out.mkdir(exist_ok=True, parents=True)
    pdf = out / (STEM + ".pdf")
    fig.savefig(pdf, format="pdf", metadata={
        "Title": "Discovery and certain agreement at every switching fraction",
        "CreationDate": None, "ModDate": None, "Creator": "Matplotlib",
        "Producer": "Matplotlib PDF backend"})
    with pymupdf.open(pdf) as doc:
        page = doc[0]
        assert len(doc) == 1 and not page.get_images()
        assert all(item[1] == "ttf" for item in page.get_fonts())
        labels = page.get_text("words")
        assert all(0 < x0 < x1 < page.rect.width and 0 < y0 < y1 < page.rect.height
                   for x0, y0, x1, y1, *_ in labels)
        assert len([w for w in labels if w[4] == "100%"]) == 4
        assert max(w[2] for w in labels) <= page.rect.width - 5
        page.get_pixmap(dpi=600, alpha=False).save(pdf.with_suffix(".png"))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", nargs="?", type=Path,
                        default=Path(__file__).with_name(STEM + ".csv"))
    parser.add_argument("--out", type=Path, default=Path("."))
    args = parser.parse_args()
    plot(schedules(args.csv_path), args.out)
