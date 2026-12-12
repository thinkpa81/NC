"""Draw Figure 1 and record every displayed observation in a tagged source CSV."""
import argparse
import csv
from collections import Counter
from itertools import combinations, product
from pathlib import Path

INK = "#17232A"
MUTED = "#53636B"
TEAL = "#00766B"
ORANGE = "#A44912"
PALE = "#F9E3D1"
BLUE = "#E7F0F1"
LINE = "#BECACE"


def counts_for_example():
    places = [f"{country}{number}" for country in "AB" for number in range(1, 5)]
    truth = {"A1", "B1"}
    screen = {"B1"}
    candidates = [set(a+b) for a,b in product(combinations(places[:4],1), combinations(places[4:],1))]
    orders = [["B2","A1","A2","A3","B1","A4","B3","B4"],
              ["B1","A2","A3","A4","B2","B3","B4","A1"]]
    tracks = []
    for k,order in enumerate(orders,1):
        stages=[]
        for t in range(9):
            checked=set(order[:t])
            compatible=[choice for choice in candidates if not checked & (choice ^ truth)]
            remaining=[len((choice ^ screen) - checked) for choice in compatible]
            stages.append(dict(panel="c",order=k,opening=t,region=order[t-1] if t else "",
                               official_label=int(order[t-1] in truth) if t else "",
                               reconstructed_label=int(order[t-1] in screen) if t else "",
                               possible_completions=len(compatible),
                               maximum_unopened_discrepancies=max(remaining),
                               actual_unopened_discrepancies=len((truth ^ screen)-checked)))
        d=next(s["opening"] for s in stages if s["actual_unopened_discrepancies"]==0)
        i=next(s["opening"] for s in stages if s["possible_completions"]==1)
        c=next(s["opening"] for s in stages if s["maximum_unopened_discrepancies"]==0)
        assert c == max(d,i)
        for s in stages:
            s["milestone"]=", ".join(label for label,when in [("D",d),("I",i),("C",c)] if when==s["opening"])
        tracks.append(stages)
    return tracks


def make_figure(rows, out, data_only=False):
    band = [r for r in rows if int(r["in_75_band_feb2026"])]
    matrix = Counter((int(r["issued_category"]),int(r["category_feb2026"])) for r in band)
    mismatch = [r for r in band if int(r["category_disagreement"])]
    assert len(band)==28 and len(mismatch)==5
    source=[dict(panel="a",region=r["code"],official_label=r["issued_category"],
                 reconstructed_label=r["category_feb2026"],july2019_score=r["historical_score"],
                 feb2026_score=r["feb2026_score"]) for r in band]
    for r in mismatch:
        source.append(dict(panel="b",region=r["code"],official_label=r["issued_category"],
                           reconstructed_label=r["category_feb2026"],july2019_score=r["historical_score"],
                           feb2026_score=r["feb2026_score"]))
    example=counts_for_example()
    for trace in example:
        source.extend(trace)
    columns=list(dict.fromkeys(k for r in source for k in r))
    with (out/"Figure_1.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=columns,lineterminator="\n");w.writeheader();w.writerows(source)
    if data_only:
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8,"text.color":INK,"axes.labelcolor":INK,
                         "axes.edgecolor":LINE,"xtick.color":MUTED,"ytick.color":MUTED,"pdf.fonttype":42,
                         "svg.fonttype":"none","savefig.facecolor":"white"})
    fig=plt.figure(figsize=(7.05,5.26),layout=None)
    fig.text(.015,.973,"a",weight="bold",fontsize=12,va="top")
    fig.text(.049,.967,"Eligibility near the 75% boundary",fontsize=9.4,weight="bold",va="top")
    fig.text(.514,.973,"b",weight="bold",fontsize=12,va="top")
    fig.text(.550,.967,"The five discordant regions",fontsize=9.4,weight="bold",va="top")
    ax=fig.add_axes([.015,.56,.463,.35]);ax.set_xlim(0,4.35);ax.set_ylim(0,3.3);ax.axis("off")
    ax.text(2.75,3.12,"Reconstructed from 2026 accounts",ha="center",fontsize=7.4)
    ax.text(.07,2.65,"Issued in 2021",ha="left",fontsize=7.3,weight="bold")
    for j,txt in enumerate(["Less developed","Transition"]):
        ax.text(2.05+j*1.42,2.65,txt,ha="center",fontsize=7.4)
    for i,txt in enumerate(["Less developed","Transition"]):
        y=1.55-i*.96
        ax.text(.07,y+.43,txt,ha="left",va="center",fontsize=7.4)
        for j in range(2):
            x=1.36+j*1.42
            ax.add_patch(Rectangle((x,y),1.38,.88,color=BLUE if i==j else PALE,lw=0))
            ax.text(x+.69,y+.44,str(matrix[i+1,j+1]),ha="center",va="center",
                    size=14,weight="bold",color=INK if i==j else ORANGE)
    ax.text(.07,.10,"28 regions within five index points of 75 in 2026",fontsize=7.1,color=MUTED)
    bx=fig.add_axes([.61,.624,.352,.235])
    known=[float(r["historical_score"]) for r in mismatch];later=[float(r["feb2026_score"]) for r in mismatch]
    for i,(u,v) in enumerate(zip(known,later)):
        bx.plot([u,v],[i,i],color="#7D8C91",lw=1.45,zorder=1)
    bx.scatter(known,range(5),s=26,color="white",edgecolor=INK,linewidth=1.0,zorder=3,label="July 2019")
    bx.scatter(later,range(5),s=25,color=ORANGE,zorder=4,label="February 2026")
    bx.axvline(75,color="#697C83",lw=1.0,ls=(0,(3,2)),zorder=0)
    bx.set_xlim(72,79);bx.set_ylim(4.6,-.6);bx.set_xticks([72,74,75,76,78])
    bx.set_yticks(range(5),[r["code"] for r in mismatch],fontsize=7.5)
    bx.tick_params(axis="y",length=0,pad=5);bx.tick_params(axis="x",length=2,labelsize=7.4)
    bx.spines[["left","top","right"]].set_visible(False)
    bx.legend(bbox_to_anchor=(-.02,1.12),loc="center left",ncol=2,frameon=False,
              handletextpad=.3,columnspacing=1.0,fontsize=7.0,borderpad=0)
    bx.set_xlabel("GDP per person in PPS (EU27 = 100)",fontsize=7.1,labelpad=3)
    fig.add_artist(plt.Line2D([.015,.985],[.509,.509],transform=fig.transFigure,linewidth=.65,color=LINE))
    fig.text(.015,.477,"c",weight="bold",fontsize=12,va="top")
    fig.text(.049,.472,"Two inspection orders on the same eight-region roster",fontsize=9.4,weight="bold",va="top")
    fig.text(.049,.421,"One eligible region per country. A1 and B1 are officially eligible. The screen lists only B1.",fontsize=7.5,color=MUTED)
    cx=fig.add_axes([.031,.089,.941,.287]);cx.axis("off");cx.set_xlim(-1.55,8.04);cx.set_ylim(-.49,2.9)
    cx.text(-1.45,2.63,"Opening",fontsize=7.3,color=MUTED,va="center")
    for i in range(8):cx.text(i+.46,2.63,str(i+1),fontsize=7.7,color=MUTED,ha="center",va="center")
    for k,trace in enumerate(example,1):
        y=1.61-(k-1)*1.42
        cx.text(-1.45,y+.18,"Order "+str(k),fontsize=8,weight="bold",va="center")
        for s in trace[1:]:
            x=s["opening"]-1
            mismatch_now=s["region"]=="A1"
            cx.add_patch(Rectangle((x,y-.17),.9,.69,color=PALE if mismatch_now else "#EEF2F3",lw=0))
            cx.text(x+.45,y+.17,s["region"],fontsize=8.4,ha="center",va="center",color=ORANGE if mismatch_now else INK)
            if s["milestone"]:
                cx.text(x+.45,y-.31,s["milestone"],fontsize=7.6,ha="center",va="top",weight="bold",color=TEAL)
    fig.text(.049,.033,"D  Last discrepancy opened",fontsize=7.3)
    fig.text(.365,.033,"I  All issued labels identified",fontsize=7.3)
    fig.text(.680,.033,"C  All unopened labels agree",fontsize=7.3)
    for ext in ("pdf","png"):
        fig.savefig(out/("Figure_1."+ext),dpi=450,pad_inches=0,metadata={"Title":"Regional eligibility and audit stopping times"} if ext=="pdf" else None)
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--eu",type=Path,required=True,help="eu_policy_exposure_by_id.csv from check_policy_exposure.py")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--data-only",action="store_true",help="Rebuild Figure_1.csv and skip the PDF and PNG renders")
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    with args.eu.open(encoding="utf-8",newline="") as f:
        make_figure(list(csv.DictReader(f)),args.out,args.data_only)
