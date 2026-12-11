"""Reconcile and plot Strategy's consolidated cash flows for the September 2026 quarter."""
import csv
from decimal import Decimal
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
        raise ValueError("Bitcoin purchases and sales do not reconcile to the change in holdings.")
    if (amounts["class_a_proceeds_used_for_bitcoin"] + amounts["proceeds_used_for_other_treasury_purposes"]
            != amounts["total_proceeds_used_in_btc_yield_table"]):
        raise ValueError("The separate issuance-use table does not reconcile.")
    uses = amounts["bitcoin_sale_proceeds_for_preferred_dividends"] + amounts["bitcoin_sale_proceeds_for_strc_repurchases"]
    if abs(uses - amounts["bitcoin_sale_proceeds"]) >= Decimal("0.10"):
        raise ValueError("The disclosed uses of Bitcoin sale proceeds differ beyond rounding precision.")
    return amounts


def quarter_cash_bridge():
    """Return Q3 sources and uses in USD thousands. The cash balances are point-in-time amounts."""
    with (SOURCES / "quarter-cash-statements.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        next(reader)
        balances = {item: (int(june), int(september)) for item, june, september in reader}
    q = {item: september - june for item, (june, september) in balances.items()}
    sources = {
        "Net Class A share sales": q["common_offering_proceeds"] + q["common_offering_costs"],
        "Bitcoin sale receipts": q["bitcoin_sale_receipts"],
        "Net operating cash": q["operating_cash_flow"],
        "Employee share plans": q["employee_option_exercises"] + q["employee_share_plan"],
    }
    uses = {
        "Short-term investments, net": -(q["short_term_investment_purchases"] + q["short_term_investment_sales_and_maturities"]),
        "STRC repurchases": -q["preferred_repurchases"],
        "Increase in cash": q["period_end_cash"],
        "Bitcoin purchases": -q["bitcoin_purchases"],
        "Preferred dividends": -q["preferred_dividends"],
        "Other outflows and FX": -(q["capital_expenditure"] + q["preferred_offering_costs"] +
                                   q["other_financing_payments"] + q["fx_effect"]),
    }
    if q["preferred_offering_proceeds"] or q["convertible_note_repayments"]:
        raise ValueError("Additional preferred proceeds or note principal require a separate flow.")
    if sum(sources.values()) != sum(uses.values()):
        raise ValueError("The sources and uses of cash do not balance.")
    cash_change = q["operating_cash_flow"] + q["net_investing_cash_flow"] + q["net_financing_cash_flow"] + q["fx_effect"]
    if not cash_change == q["net_change_in_cash"] == q["period_end_cash"]:
        raise ValueError("Quarterly flows do not reconcile the two period-end cash balances.")
    reported = reported_amounts()
    if abs(sources["Net Class A share sales"] - 1000 * reported["class_a_atm_net_proceeds"]) > 1:
        raise ValueError("The cash statement differs from the reported common offering by more than $1,000.")
    if uses["Bitcoin purchases"] != 1000 * reported["class_a_proceeds_used_for_bitcoin"]:
        raise ValueError("Quarterly Bitcoin purchases differ from the reported allocation of share proceeds.")
    if uses["Preferred dividends"] != 1000 * reported["total_preferred_cash_dividends"]:
        raise ValueError("Quarterly preferred dividends differ from the company's dividend payment table.")
    if not (1000 * reported["bitcoin_sale_proceeds_for_strc_repurchases"] <= uses["STRC repurchases"] and
            1000 * reported["bitcoin_sale_proceeds_for_preferred_dividends"] <= uses["Preferred dividends"]):
        raise ValueError("A Bitcoin-funded payment exceeds the quarter's total for that use.")
    sales_to_september = reported["bitcoin_sale_value_through_june"] + reported["bitcoin_sale_proceeds"]
    if 1000 * sales_to_september != balances["bitcoin_sale_receipts"][1]:
        raise ValueError("Cumulative Bitcoin sales and receipts do not reconcile by September.")
    return sources, uses


def ribbon(ax, x0, x1, y0, y1, height, color):
    """Connect two bottom coordinates with a constant-width band."""
    mid = (x0 + x1) / 2
    vertices = [(x0, y0), (mid, y0), (mid, y1), (x1, y1), (x1, y1 + height),
                (mid, y1 + height), (mid, y0 + height), (x0, y0 + height), (x0, y0)]
    path = PlotPath(vertices, [PlotPath.MOVETO, *[PlotPath.CURVE4] * 3, PlotPath.LINETO,
                               *[PlotPath.CURVE4] * 3, PlotPath.CLOSEPOLY])
    ax.add_patch(PathPatch(path, facecolor=color, edgecolor="#666666", linewidth=0.35))


def sankey():
    sources, uses = quarter_cash_bridge()
    total = sum(sources.values())
    fig = plt.figure(figsize=(6.45, 3.28), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 6.45), ylim=(0, 3.28))
    ax.axis("off")
    left, center, right = 1.63, 2.94, 4.11
    bundle_top, bundle_height = 2.46, 1.47

    for x, title, align in [(left - .09, "Cash sources", "right"), (center, "Total cash flows", "center"),
                             (right + .09, "Cash uses and balances", "left")]:
        ax.text(x, 3.13, title, ha=align, va="center", weight="bold", fontsize=9.3, color=INK)
    ax.text(center, 2.88, f"${total / 1000:,.1f}m", ha="center", va="center", fontsize=9.0, color=INK)

    def draw_side(flows, centers, outside, incoming):
        top = bundle_top
        for (name, amount), y in zip(flows.items(), centers, strict=True):
            height = bundle_height * amount / total
            top -= height
            bottom = y - height / 2
            if incoming:
                ribbon(ax, outside, center, bottom, top, height, "#d3d3d3")
            else:
                ribbon(ax, center, outside, top, bottom, height, "#d3d3d3")
            ax.add_patch(Rectangle((outside - .014, bottom), .028, height, facecolor=INK, edgecolor="none"))
            offset, align = (-.09, "right") if incoming else (.09, "left")
            ax.text(outside + offset, y + .022, name, ha=align, va="bottom", color=INK, fontsize=8.65)
            ax.text(outside + offset, y - .018, f"${amount / 1000:,.1f}m", ha=align, va="top", color=INK, fontsize=8.4)
    draw_side(sources, (2.18, 1.22, .75, .28), left, True)
    draw_side(uses, (2.60, 2.01, 1.55, 1.12, .69, .26), right, False)
    ax.add_patch(Rectangle((center - .028, bundle_top - bundle_height), .056, bundle_height,
                           facecolor=INK, edgecolor="none"))
    return fig
