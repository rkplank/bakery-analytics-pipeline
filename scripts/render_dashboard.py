"""Redraw three dashboard pages from the synthetic CSVs in sample_data/.

These are matplotlib recreations of the page layouts, not screenshots of the
client's Data Studio dashboard.

Usage:  python scripts/render_dashboard.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "sample_data", ROOT / "docs" / "images"
INK, MUTED, GRID, PLANE = "#191919", "#666666", "#e6e6e6", "#f9f9f9"
COLORS = {"Store A": "#257de0", "Store B": "#f47230", "Store C": "#00b894", "Store D": "#f2a600"}
BLUE = "#257de0"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.edgecolor": GRID,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False, "axes.grid": True, "axes.axisbelow": True,
                     "grid.color": GRID, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.titlepad": 12, "figure.facecolor": PLANE, "xtick.major.size": 0, "ytick.major.size": 0})
KILO = FuncFormatter(lambda v, _: f"${v / 1000:,.0f}K" if v else "$0")


def load(name):
    return pd.read_csv(DATA / f"{name}.csv")


def page(title, height):
    fig = plt.figure(figsize=(15, height))
    fig.text(0.05, 1 - 0.42 / height, title, fontsize=22, fontweight="bold", va="center")
    fig.text(0.95, 1 - 0.42 / height, "Synthetic data. Recreated layout, not a client screenshot.",
             fontsize=11, color=MUTED, ha="right", va="center")
    return fig


def lines(ax, df, col, title, fmt=None):
    wide = df.pivot(index="fiscal_year_week", columns="location_name", values=col).sort_index()
    for name in wide:
        ax.plot(range(len(wide)), wide[name], color=COLORS[name], lw=2, label=name, solid_capstyle="round")
    step = 13
    ax.set_xticks(range(0, len(wide), step), [wide.index[i].replace("-", "\n") for i in range(0, len(wide), step)])
    ax.set_title(title)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(bottom=0)
    if fmt:
        ax.yaxis.set_major_formatter(fmt)
    ax.legend(ncols=4, frameon=False, loc="upper right", bbox_to_anchor=(1, 1.13), labelcolor=MUTED, handlelength=1.4)


def hbars(ax, series, title, fmt, colors=BLUE, xlim=None):
    series = series[::-1]
    if isinstance(colors, dict):
        colors = [colors[i] for i in series.index]
    ax.barh(series.index, series, color=colors, height=0.6)
    for i, v in enumerate(series):
        ax.annotate(fmt(v), (v, i), xytext=(6, 0), textcoords="offset points", va="center", color=INK, fontsize=11)
    ax.set_title(title)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, xlim or series.max() * 1.16)
    ax.tick_params(axis="y", labelcolor=INK)


def executive():
    waste, guest = load("weekly_waste"), load("guest_feedback")
    fig = page("Executive Overview", 11.5)
    recent = waste[waste.fiscal_year != "FY2024"]
    for i, (name, g) in enumerate(recent.groupby("location_name")):
        ax = fig.add_axes([0.05 + i * 0.2275, 0.79, 0.2175, 0.12], facecolor="white")
        ax.set(xticks=[], yticks=[])
        ax.grid(False)
        ax.plot([0.05], [0.8], "s", color=COLORS[name], ms=10, transform=ax.transAxes)
        ax.text(0.10, 0.8, f"{name} net sales, FY25 to FY26 YTD", transform=ax.transAxes, va="center", color=MUTED, fontsize=10)
        ax.text(0.04, 0.44, f"${g.net_sales.sum() / 1e6:.2f}M", transform=ax.transAxes, va="center", fontsize=25, fontweight="bold")
        ax.text(0.04, 0.14, f"Average ticket ${g.avg_ticket.mean():.2f}", transform=ax.transAxes, va="center", color=MUTED)
    lines(fig.add_axes([0.05, 0.45, 0.55, 0.26]), recent, "net_sales", "Weekly net sales", KILO)
    osat = guest.groupby("location_name")["Overall Satisfaction"].mean()
    hbars(fig.add_axes([0.70, 0.45, 0.25, 0.26]), osat, "Overall satisfaction", lambda v: f"{v:.1f}", COLORS, 105)
    lines(fig.add_axes([0.05, 0.08, 0.55, 0.26]), recent, "waste_cost", "Weekly waste cost", FuncFormatter(lambda v, _: f"${v:,.0f}"))
    hbars(fig.add_axes([0.70, 0.08, 0.25, 0.26]), recent.groupby("location_name").splh.mean(), "Sales per labor hour", lambda v: f"${v:.0f}", COLORS)
    return fig


def products():
    pmix, disc = load("weekly_pmix"), load("weekly_discounts")
    fig = page("Product Mix & Discounts", 10.5)
    top = pmix.groupby("display_name")[["item_sales", "item_quantity"]].sum()
    hbars(fig.add_axes([0.15, 0.49, 0.31, 0.37]), top.item_sales.nlargest(10), "Top products by revenue", lambda v: f"${v / 1e6:.2f}M")
    hbars(fig.add_axes([0.63, 0.49, 0.32, 0.37]), top.item_quantity.nlargest(10), "Top products by units", lambda v: f"{v / 1000:,.0f}K")
    fig.axes[0].xaxis.set_major_formatter(KILO)
    fig.axes[1].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:,.0f}K" if v else "0"))
    ax = fig.add_axes([0.05, 0.08, 0.90, 0.29])
    weekly = disc.groupby("fiscal_year_week").discount_total.sum().sort_index()
    ax.plot(range(len(weekly)), weekly, color=BLUE, lw=2)
    ax.fill_between(range(len(weekly)), weekly, color=BLUE, alpha=0.1)
    ax.set_xticks(range(0, len(weekly), 13), [weekly.index[i].replace("-", "\n") for i in range(0, len(weekly), 13)])
    ax.grid(axis="x", visible=False)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(KILO)
    ax.set_title(f"Weekly discounts, all stores (total ${weekly.sum():,.0f})")
    return fig


def guests():
    g = load("guest_feedback")
    fig = page("Guest Experience", 10.5)
    hbars(fig.add_axes([0.09, 0.49, 0.27, 0.37]), g.groupby("location_name")["Overall Satisfaction"].mean(), "Overall satisfaction by store", lambda v: f"{v:.1f}", COLORS, 105)
    ltr = g.pivot(index="fiscal_year_week", columns="location_name", values="Likelihood to Recommend").sort_index()
    smooth = ltr.rolling(6, min_periods=6).mean().stack().rename("v").reset_index()
    ax = fig.add_axes([0.44, 0.49, 0.51, 0.37])
    lines(ax, smooth, "v", "Recommend, 6-wk avg")
    ax.set_ylim(60, 100)
    ax.tick_params(axis="x", pad=8)
    dims = ["Overall Satisfaction", "Likelihood to Recommend", "Overall Value of Price", "Quality of Products",
            "Friendliness of Associates", "Checkout Experience", "Problem Resolution"]
    m = g.groupby("location_name")[dims].mean()
    ax = fig.add_axes([0.09, 0.05, 0.86, 0.33])
    ramp = matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#cce3fd", "#338ced", "#0e3d7e"])
    ax.pcolormesh(m.values, cmap=ramp, vmin=20, vmax=100, edgecolor=PLANE, linewidth=3)
    for i in range(len(m)):
        for j in range(len(dims)):
            v = m.iloc[i, j]
            ax.text(j + 0.5, i + 0.5, f"{v:.1f}", ha="center", va="center", color="white" if v > 62 else INK, fontsize=12)
    ax.set_xticks([j + 0.5 for j in range(len(dims))], [d.replace(" of ", " of\n").replace("Likelihood to", "Likelihood to\n").replace("Overall ", "Overall\n").replace("Checkout ", "Checkout\n").replace("Problem ", "Problem\n") for d in dims])
    ax.set_yticks([i + 0.5 for i in range(len(m))], m.index)
    ax.xaxis.tick_top()
    ax.invert_yaxis()
    ax.grid(False)
    ax.spines[:].set_visible(False)
    ax.tick_params(labelcolor=INK)
    return fig


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, build in {"executive-overview": executive, "products-discounts": products, "guest-experience": guests}.items():
        fig = build()
        fig.savefig(OUT / f"dashboard-{name}.png", dpi=110, metadata={"Software": None})
        plt.close(fig)
        print(f"wrote docs/images/dashboard-{name}.png")
