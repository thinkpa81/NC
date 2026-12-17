"""Render figure 4 from a single CSV. Python 3.10+, matplotlib and PyMuPDF."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
from matplotlib.figure import Figure
from matplotlib.patches import Polygon
import pymupdf


W, H = 163 / 25.4 * 72, 282
INK, RULE = "#123745", "#d4e1e4"
BLUE, TEAL, ORANGE = "#245d77", "#00766b", "#aa562b"


def assemble(folder, out):
    """Rebuild the plotting CSV from independently computed order and feasibility tables."""
    with (folder/"feasible_gains.csv").open(encoding="utf-8-sig",newline="") as f:
        gains = list(csv.DictReader(f))
    with (folder/"order_endpoints.csv").open(encoding="utf-8-sig",newline="") as f:
        ends = list(csv.DictReader(f))
    fields = ("panel","case","roster","n","minimum","maximum","observed","C_T","C_M")
    labels = {"EU_issued":"Europe", "US_issued_FY2022":"FY2022 early", "FY2022_latest":"FY2022 latest"}
    out.mkdir(parents=True,exist_ok=True)
    path = out/"Figure_4.csv"
    with path.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        for r in gains:
            if r["panel"] not in {"anchor","additional"}:
                continue
            case = r["case"]
            group = [x for x in ends if x["case"]==case and x["panel"]==r["panel"]]
            assert len(group)==3 and all(x["n"]==r["n"] for x in group)
            endpoints = {x["order"]:int(x["C"]) for x in group}
            m,t = endpoints["mode_last"],endpoints["distance10_then_mode_last"]
            assert t-m==int(r["realised_C_T_minus_C_M"])
            writer.writerow(dict(panel=r["panel"],case=case,roster=labels.get(case,case[:6]),
                                 n=r["n"],minimum=r["min_C_T_minus_C_M"],
                                 maximum=r["max_C_T_minus_C_M"],observed=t-m,C_T=t,C_M=m))
    return path


def read_data(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows)==len({r["case"] for r in rows})==13
    assert [r["panel"] for r in rows] == ["anchor"]*3 + ["additional"]*10
    for r in rows:
        for name in ("minimum","observed","maximum","C_T","C_M","n"):
            r[name] = int(r[name])
        assert 0 <= min(r["C_M"],r["C_T"]) <= max(r["C_T"],r["C_M"]) <= r["n"]
        assert -2600 <= r["minimum"] <= 0 <= r["observed"] <= r["maximum"] <= 2600
        assert r["observed"] == r["C_T"] - r["C_M"] <= 250
    return rows


def signed(number):
    return f"{number:+,}".replace("-","−") if number else "0"


def plot(rows, out):
    mpl.rcdefaults()
    mpl.rcParams.update({"font.family":"DejaVu Sans","pdf.fonttype":42,
                         "pdf.use14corefonts":False,"text.usetex":False,"path.simplify":False})
    fig = Figure(figsize=(W/72, H/72), facecolor="white")
    ax = fig.add_axes((0,0,1,1),frameon=False)
    ax.set_xlim(0,W)
    ax.set_ylim(H,0)
    ax.axis("off")

    def label(x,y,s,align="center",color=INK,bold=False,size=7.8):
        ax.text(x,y,s,fontsize=size,ha=align,va="center",color=color,
                fontweight="bold" if bold else "normal",zorder=5,
                bbox=dict(boxstyle="square,pad=0.10",facecolor="white",edgecolor="none"))

    def line(x,y,u,v,c=RULE,w=1.0):
        ax.plot((x,u),(y,v),color=c,lw=w,solid_capstyle="butt",zorder=1)

    def extreme(x,y,sign):
        # Place the vertical base at the exact value. Each marker points outward.
        ax.add_patch(Polygon([(x,y-3.0),(x+sign*5.2,y),(x,y+3.0)],
                             facecolor=BLUE if sign<0 else TEAL,
                             edgecolor="none",zorder=4))

    def observed(x,y):
        ax.plot(x,y,marker="o",markersize=5.8,markerfacecolor=ORANGE,
                markeredgecolor="white",markeredgewidth=1.0,linestyle="none",zorder=4)

    def xa(v):
        return 190 + v * 87 / 2500

    def xb(v):
        return 333 + v * 99 / 250

    label(83,7,"a",align="left",bold=True,size=9.5)
    label(95,7,"Extremes allowed by group counts",align="left",bold=True,size=8.8)
    label(331,7,"b",align="left",bold=True,size=9.5)
    label(343,7,"Issued rosters",align="left",bold=True,size=8.8)
    label(3,23,"Roster",align="left",bold=True,size=8.0)
    extreme(112,23,-1)
    label(118,23,"Minimum",align="left",color=BLUE,size=8)
    extreme(212,23,1)
    label(222,23,"Maximum",align="left",color=TEAL,size=8)
    observed(340,23)
    label(348,23,"Observed difference",align="left",color=ORANGE,size=8)
    for v in (-2500,-1250,0,1250,2500):
        line(xa(v),32,xa(v),234,"#81959a" if v==0 else RULE)
        label(xa(v),242,signed(v),size=7.5)
    for v in (0,125,250):
        line(xb(v),32,xb(v),234,"#81959a" if v==0 else RULE)
        label(xb(v),242,signed(v),size=7.5)
    line(3,78,455,78)
    for i,r in enumerate(rows):
        y = 40 + i*14.95 + (7 if i>=3 else 0)
        label(3,y,r["roster"],align="left")
        for sign,field in ((-1,"minimum"),(1,"maximum")):
            value = r[field]
            x = xa(value)
            extreme(x,y,sign)
            label(x + sign*7.4,y,signed(value),align="right" if sign<0 else "left",
                  color=BLUE if sign<0 else TEAL)
        x = xb(r["observed"])
        observed(x,y)
        label(x+5.5,y,signed(r["observed"]),align="left",color=ORANGE)
    label(xa(0) - 5,256,"← Two-stage uses fewer checks",align="right",size=7.55,color=BLUE)
    label(xa(0) + 5,256,"Modal-last uses fewer checks →",align="left",size=7.55,color=TEAL)
    label(W/2,273,"Difference in checks to certify agreement (two-stage minus modal-last)",size=8.4)
    out.mkdir(parents=True,exist_ok=True)
    path = out/"Figure_4.pdf"
    fig.savefig(path,format="pdf",metadata={"Title":"Feasible and observed differences in certification",
                "CreationDate":None,"ModDate":None,"Creator":"Matplotlib","Producer":"Matplotlib PDF backend"})
    with pymupdf.open(path) as doc:
        page = doc[0]
        assert len(doc)==1 and not page.get_images()
        assert all(item[1]=="ttf" for item in page.get_fonts())
        assert abs(page.rect.width-W)<.001
        assert all(0<x0<x1<W and 0<y0<y1<H for x0,y0,x1,y1,*_ in page.get_text("words"))
        page.get_pixmap(dpi=600,alpha=False).save(path.with_suffix(".png"))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("csv_path",nargs="?",type=Path,default=Path(__file__).with_name("Figure_4.csv"))
    parser.add_argument("--out",type=Path,default=Path("."))
    parser.add_argument("--build-from",type=Path,help="Rebuild the CSV from two analytical tables in this folder.")
    args=parser.parse_args()
    source = assemble(args.build_from,args.out) if args.build_from else args.csv_path
    plot(read_data(source),args.out)
