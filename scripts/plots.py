"""Render the journal figures from the historical records, October outputs and quarterly filing."""
import csv
from datetime import date
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.ticker import MaxNLocator
import numpy as np

from .quarter_flows import sankey
from .upstream import ROOT

SOURCES = ROOT / "sources"
OCTOBER = SOURCES / "october"
POLICIES = [f"{family}_{target}m" for target in (3, 12) for family in ("common", "dual", "capped", "retire")]
NAMES = ["Common", "Dual", "Capped dual", "Retirement"]
LABELS = [f"{name} · {target}m" for target in (3, 12) for name in NAMES]
INK = "#242424"


def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def timeline():
    events = csv_rows(SOURCES / "timeline.csv")
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(8.3, 4.55), gridspec_kw={"height_ratios":[2.4,1]})
    fig.subplots_adjust(left=.17, right=.975, top=.93, bottom=.11, hspace=.44)
    top.set_xlim(0, 1)
    top.set_ylim(len(events)-.7, -.3)
    top.axis("off")
    top.set_title("A   Changes in financing", loc="left", weight="bold", x=-.16)
    top.plot([-.14,-.14], [0,len(events)-1], color=".4", lw=1, clip_on=False)
    for i, row in enumerate(events):
        top.plot(-.14, i, "o", color=INK, ms=4.5, clip_on=False)
        top.text(-.11,i,row["date_label"],weight="bold",va="center")
        top.text(.11,i,row["event"],va="center")
    bottom.set_title("B   Periods checked against filings", loc="left", weight="bold", x=-.16)
    windows = csv_rows(SOURCES / "verification-windows.csv")
    xstart, xend = date(2020,1,1), date(2026,6,30)
    for i, row in enumerate(windows):
        bottom.hlines(i,xstart,xend,lw=.7,color=".8")
        bottom.hlines(i,date.fromisoformat(row["start"]),date.fromisoformat(row["end"]),lw=5,color=".25")
    bottom.set_ylim(1.5,-.5)
    bottom.set_yticks([0,1],labels=[r["series"] for r in windows])
    bottom.set_xlim(xstart,xend)
    bottom.set_xticks([date(2020,1,1),date(2022,1,1),date(2024,1,1),xend],labels=["2020","2022","2024","June 2026"])
    bottom.get_xticklabels()[-1].set_ha("right")
    bottom.tick_params(axis="y",length=0)
    bottom.spines[["top","left","right"]].set_visible(False)
    return fig


def diagram(key):
    data = read_json(SOURCES / "diagrams.json")[key]
    fig, ax = plt.subplots(figsize=(8.25,4.55 if key=="workflow" else 3.95))
    fig.subplots_adjust(left=.015,right=.985,top=.985,bottom=.015)
    ax.set(xlim=(0,1),ylim=(0,1))
    ax.axis("off")
    nodes = {row[0]:row for row in data["nodes"]}
    for name, title, detail, x, y, w, h in nodes.values():
        shade = ".93" if name in ("evidence","external","ledger","review","settle") else "white"
        ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0.003,rounding_size=0.012",
                                    facecolor=shade,edgecolor=".4",linewidth=1))
        ax.text(x,y+h*.18,title,ha="center",va="center",weight="bold",size=10)
        ax.text(x,y-h*.18,detail,ha="center",va="center",size=8.7)
    for src,dest in data["edges"]:
        _,_,_, x1,y1,w1,h1 = nodes[src]
        _,_,_, x2,y2,w2,h2 = nodes[dest]
        if abs(y1-y2)<.01:
            direction=1 if x2>x1 else -1
            start,end=(x1+direction*w1/2,y1),(x2-direction*w2/2,y2)
        else:
            direction=1 if y2>y1 else -1
            start,end=(x1,y1+direction*h1/2),(x2,y2-direction*h2/2)
            if key=="workflow" and dest=="ledger":
                end=(x2+(-.11 if x1<x2 else .11),end[1])
        ax.annotate("",xy=end,xytext=start,arrowprops={"arrowstyle":"-|>","color":".4","lw":1.15})
    if key=="transactions":
        ax.text(.275,.57,"Next decision",size=8,color=".4",va="center")
        ax.text(.5,.055,data["footer"],ha="center",va="center",fontsize=9.5)
    return fig


def heatmap():
    lookup={(r["policy"],r["horizon"]):r for r in read_json(OCTOBER/"attainment.json")}
    fields=["cash_service","preferred_continuity","common_preservation","joint_success","bitcoin_growth"]
    fig,axes=plt.subplots(1,2,figsize=(9.0,3.45),sharey=True)
    fig.subplots_adjust(left=.17,right=.985,bottom=.105,top=.90,wspace=.085)
    for panel,(ax,year) in enumerate(zip(axes,(2031,2033))):
        rows=[lookup[p,f"{year}-06-30"] for p in POLICIES]
        if not all(row["n"]==2000 for row in rows):
            raise ValueError("Figure 4 denominator differs")
        vals=np.array([[row[f] for f in fields] for row in rows])
        ax.imshow(vals,aspect="auto",interpolation="nearest",cmap="Greys",vmin=0,vmax=2150)
        for (i,j),v in np.ndenumerate(vals):
            ax.text(j,i,f"{v:,}",ha="center",va="center",fontsize=8,color="white" if v>1530 else INK)
        ax.set_xticks(range(5),["Cash","Pref.","Backing","Joint","BTC/sh."])
        ax.set_yticks(range(8),LABELS)
        ax.set_xticks(np.arange(-.5,5,1),minor=True)
        ax.set_yticks(np.arange(-.5,8,1),minor=True)
        ax.grid(which="minor",color=".8",linewidth=.35)
        ax.axhline(3.5,color=".45",lw=1.2)
        ax.tick_params(which="both",length=0,labelleft=panel==0)
        ax.spines[:].set_visible(False)
        ax.set_title(f"June {year}",weight="bold")
    return fig


def regret():
    records={r["policy"]:r for r in csv_rows(OCTOBER/"regret.csv")}
    fig,axes=plt.subplots(1,2,figsize=(8.5,3.75),sharey=True)
    fig.subplots_adjust(left=.17,right=.985,top=.895,bottom=.28,wspace=.22)
    panels = [(axes[0],"residual_median_dollars","residual_p90_dollars",1,"A   Dollar backing","Dollars per common share"),
              (axes[1],"accumulation_median_satoshis","accumulation_p90_satoshis",1000,"B   Bitcoin per share","Thousand satoshis per common share")]
    for ax,low,high,scale,title,xlabel in panels:
        for i,policy in enumerate(POLICIES):
            row=records[policy]
            if int(row["shared_survivors"])!=1740:
                raise ValueError("Figure 5 comparison group differs")
            x1,x2=float(row[low])/scale,float(row[high])/scale
            ax.plot([x1,x2],[i,i],color=".4",lw=1.2)
            ax.scatter(x1,i,s=23,color=INK,zorder=3)
            ax.scatter(x2,i,s=31,marker="D",facecolors="white",edgecolors=INK,zorder=3)
        ax.set_yticks(range(len(POLICIES)),LABELS)
        ax.set_ylim(7.55,-.55)
        ax.axhline(3.5,color=".8",linewidth=.8)
        ax.tick_params(axis="y",length=0)
        ax.set_axisbelow(True)
        ax.grid(axis="x",linewidth=.5,color=".87")
        ax.spines[["top","right"]].set_visible(False)
        ax.set_title(title,loc="left",weight="bold")
        ax.set_xlabel(xlabel)
    handles=[Line2D([],[],marker="o",color=INK,ls="",label="Median"),
             Line2D([],[],marker="D",markerfacecolor="white",color=INK,ls="",label="90th percentile")]
    fig.legend(handles=handles,loc="lower center",ncol=2,frameon=False)
    return fig


def funding():
    rows=csv_rows(OCTOBER/"matched-funding.csv")
    x=np.array([float(r["BPS_change_satoshis"])/1000 for r in rows])
    y=np.array([float(r["common_backing_change_dollars"]) for r in rows])
    gain=(x>0)&(y<0)
    unchanged=(x==0)&(y<0)
    other=~(gain|unchanged)
    fig,ax=plt.subplots(figsize=(7.45,4.2))
    fig.subplots_adjust(left=.13,bottom=.26,right=.985,top=.985)
    ax.set_xlim(-42,24)
    ax.set_ylim(-37,70)
    ax.add_patch(Rectangle((0,-37),24,37,facecolor=".9",edgecolor="none",zorder=0))
    ax.axhline(0,color=".4",lw=1)
    ax.axvline(0,color=".4",lw=1)
    ax.scatter(x[other],y[other],s=27,facecolors="none",edgecolors=".25",linewidths=1)
    ax.scatter(x[gain],y[gain],s=25,facecolors=INK,edgecolors="white",linewidths=.45)
    ax.scatter(x[unchanged],y[unchanged],s=31,marker="x",color=INK,linewidths=1.4)
    key = Line2D([], [], marker="o", ls="", color=INK, label=f"More Bitcoin, less backing ({sum(gain)} paired futures)")
    fig.legend(handles=[key], loc="lower center", frameon=False)
    ax.set_xlabel("Change in Bitcoin per common share (thousand satoshis)")
    ax.set_ylabel("Change in dollar backing per common share")
    ax.spines[["top","right"]].set_visible(False)
    ax.yaxis.set_major_locator(MaxNLocator(7))
    return fig


def render_all(target):
    target.mkdir(parents=True,exist_ok=False)
    with plt.rc_context({"font.family":"DejaVu Sans","font.size":9,"text.color":INK,
                         "axes.labelcolor":INK,"axes.titlesize":11,"svg.fonttype":"none",
                         "svg.hashsalt":"strategy-financing-pathways-1","pdf.fonttype":42}):
        for i,create in enumerate((timeline,lambda:diagram("workflow"),lambda:diagram("transactions"),heatmap,regret,funding,sankey),1):
            fig=create()
            for extension in ("png","svg","pdf"):
                meta={"Date":None} if extension=="svg" else ({"CreationDate":None,"ModDate":None} if extension=="pdf" else {})
                fig.savefig(target / f"figure-{i}.{extension}",dpi=300,facecolor="white",metadata=meta)
            plt.close(fig)
