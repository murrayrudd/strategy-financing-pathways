"""Plot the Q3 2026 funding sources and uses explicitly matched in Strategy's Form 10-Q."""
import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as PlotPath

SOURCES = Path(__file__).resolve().parents[1] / "sources"
INK = "#202020"


def reported_amounts():
    with (SOURCES / "quarter-cash-flows.csv").open(encoding="utf-8", newline="") as stream:
        amounts = {row["measure"]: Decimal(row["amount"]) for row in csv.DictReader(stream)}
    with (SOURCES / "quarter-end.csv").open(encoding="utf-8", newline="") as stream:
        june, september = csv.DictReader(stream)
    units_added = amounts["bitcoin_purchased"] - amounts["bitcoin_sold"]
    if units_added != int(september["bitcoin_held"]) - int(june["bitcoin_held"]):
        raise ValueError("The purchase and sale quantities do not reconcile to closing holdings.")
    if amounts["class_a_proceeds_used_for_bitcoin"] > amounts["class_a_atm_net_proceeds"]:
        raise ValueError("Common proceeds shown exceed total common issuance.")
    if amounts["bitcoin_sale_proceeds_for_preferred_dividends"] > amounts["total_preferred_cash_dividends"]:
        raise ValueError("Sale-funded dividends exceed total cash dividends.")
    uses = amounts["bitcoin_sale_proceeds_for_preferred_dividends"] + amounts["bitcoin_sale_proceeds_for_strc_repurchases"]
    # Each disclosed use was rounded to $0.1 million independently.
    if abs(uses - amounts["bitcoin_sale_proceeds"]) >= Decimal("0.10"):
        raise ValueError("The disclosed sale proceeds and uses differ beyond rounding precision.")
    return amounts


def ribbon(ax, x0, x1, y0, y1, height, color):
    """Connect two bottom coordinates with a constant-width band."""
    mid = (x0 + x1) / 2
    vertices = [(x0, y0), (mid, y0), (mid, y1), (x1, y1), (x1, y1 + height),
                (mid, y1 + height), (mid, y0 + height), (x0, y0 + height), (x0, y0)]
    path = PlotPath(vertices, [PlotPath.MOVETO, *[PlotPath.CURVE4] * 3, PlotPath.LINETO,
                               *[PlotPath.CURVE4] * 3, PlotPath.CLOSEPOLY])
    ax.add_patch(PathPatch(path, facecolor=color, edgecolor="#585858", linewidth=0.55))


def sankey():
    amounts = reported_amounts()
    whole = {k: int(v.quantize(Decimal("1"), rounding=ROUND_HALF_UP)) for k, v in amounts.items()}
    common = whole["class_a_proceeds_used_for_bitcoin"]
    sales = whole["bitcoin_sale_proceeds"]
    dividends = whole["bitcoin_sale_proceeds_for_preferred_dividends"]
    repurchases = whole["bitcoin_sale_proceeds_for_strc_repurchases"]
    if sales != dividends + repurchases:
        raise ValueError("Sources and uses must balance on the chart's whole-million scale.")

    fig = plt.figure(figsize=(6.45, 2.22), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 6.45), ylim=(0, 2.22))
    ax.axis("off")
    source, middle, uses = 1.58, 3.05, 4.55
    scale = 0.00111
    h_common, h_sales = common * scale, sales * scale
    h_div, h_repurchase = dividends * scale, repurchases * scale
    middle_sale = .53
    middle_common = middle_sale + h_sales + .012
    light, dark = "#e3e3e3", "#9f9f9f"

    ribbon(ax, source, middle, 1.14, middle_common, h_common, light)
    ribbon(ax, middle, uses, middle_common, 1.19, h_common, light)
    ribbon(ax, source, middle, .31, middle_sale, h_sales, dark)
    ribbon(ax, middle, uses, middle_sale + h_repurchase, .69, h_div, dark)
    ribbon(ax, middle, uses, middle_sale, .17, h_repurchase, dark)
    for x, y, h in [(source, 1.14, h_common), (source, .31, h_sales),
                    (middle, middle_common, h_common), (middle, middle_sale, h_sales),
                    (uses, 1.19, h_common), (uses, .69, h_div), (uses, .17, h_repurchase)]:
        ax.add_patch(Rectangle((x - .018, y), .036, h, facecolor=INK, edgecolor="none"))
    for x, label, align in [(source-.11, "Funding source", "right"),
                            (middle, "Strategy treasury", "center"), (uses+.11, "Use of proceeds", "left")]:
        ax.text(x, 2.06, label, ha=align, va="center", weight="bold", fontsize=9.6, color=INK)

    def label(x, y, name, detail, align):
        ax.text(x, y+.073, name, ha=align, va="bottom", fontsize=9, color=INK)
        ax.text(x, y+.032, detail, ha=align, va="top", fontsize=8.5, color=INK)

    label(source-.11, 1.14+h_common/2, "Class A share sales", f"${common}m allocated", "right")
    label(source-.11, .31+h_sales/2, "Bitcoin sales", f"${sales}m received", "right")
    label(uses+.11, 1.19+h_common/2, "Bitcoin purchases", f"${common}m", "left")
    label(uses+.11, .69+h_div/2, "Preferred dividends", f"${dividends}m", "left")
    label(uses+.11, .17+h_repurchase/2, "STRC repurchases", f"${repurchases}m", "left")
    return fig
