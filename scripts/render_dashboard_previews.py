"""Render high-resolution 3-page Power BI dashboard design previews from powerbi/data/ CSVs."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PBI_DATA_DIR = PROJECT_ROOT / "powerbi" / "data"
DEFAULT_DASHBOARD_DIR = PROJECT_ROOT / "dashboard"

THEME = {
    "canvas": "#F1F5F9",
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "navy": "#0F2942",
    "teal": "#0D9488",
    "blue": "#1F5A8A",
    "amber": "#D97706",
    "coral": "#DC2626",
    "purple": "#7C3AED",
    "slate": "#64748B",
    "text": "#0F172A",
    "muted": "#475569",
}


def _fmt_gbp(x: float, _pos: int | None = None) -> str:
    if abs(x) >= 1_000_000:
        return f"£{x / 1_000_000:.2f}M"
    if abs(x) >= 1_000:
        return f"£{x / 1_000:.0f}K"
    return f"£{x:,.0f}"


def _style_card_ax(ax: plt.Axes, title: str) -> None:
    ax.set_facecolor(THEME["card"])
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for spine in ["bottom", "left"]:
        ax.spines[spine].set_color("#E2E8F0")
    ax.grid(axis="x", color="#E2E8F0", linestyle="--", linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_title(title, loc="left", fontsize=11.5, fontweight="bold", color=THEME["text"], pad=10)
    ax.tick_params(colors=THEME["muted"], labelsize=8.5)


def _draw_header(fig: plt.Figure, title: str, subtitle: str, slicers: list[str]) -> None:
    fig.patch.set_facecolor(THEME["canvas"])
    fig.text(0.025, 0.955, title, fontsize=18, fontweight="bold", color=THEME["navy"])
    fig.text(0.025, 0.925, subtitle, fontsize=9.5, color=THEME["muted"])
    # Slicer pills on top right
    x_pos = 0.975
    for slicer in reversed(slicers):
        txt = f"  Filter: {slicer}  "
        box = fig.text(
            x_pos,
            0.945,
            txt,
            fontsize=8.5,
            color=THEME["navy"],
            ha="right",
            va="center",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#CBD5E1", linewidth=1),
        )
        x_pos -= 0.14


def _draw_kpi_row(fig: plt.Figure, kpis: list[tuple[str, str, str]]) -> None:
    n = len(kpis)
    left = 0.025
    total_w = 0.95
    gap = 0.014
    card_w = (total_w - gap * (n - 1)) / n
    y0, h = 0.79, 0.105

    for idx, (label, value, sub) in enumerate(kpis):
        x0 = left + idx * (card_w + gap)
        rect = mpatches.FancyBboxPatch(
            (x0, y0),
            card_w,
            h,
            boxstyle="round,pad=0.005,rounding_size=0.01",
            facecolor=THEME["card"],
            edgecolor=THEME["border"],
            linewidth=1.1,
            transform=fig.transFigure,
        )
        fig.patches.append(rect)
        # Left accent bar
        accent = mpatches.Rectangle(
            (x0, y0 + 0.012),
            0.004,
            h - 0.024,
            facecolor=THEME["teal"] if idx % 2 == 1 else THEME["navy"],
            transform=fig.transFigure,
        )
        fig.patches.append(accent)
        fig.text(x0 + 0.014, y0 + 0.072, label.upper(), fontsize=8.2, fontweight="bold", color=THEME["muted"])
        fig.text(x0 + 0.014, y0 + 0.036, value, fontsize=16.5, fontweight="bold", color=THEME["navy"])
        fig.text(x0 + 0.014, y0 + 0.013, sub, fontsize=7.8, color=THEME["slate"])


def render_page1_sales_overview(
    fact: pd.DataFrame,
    dim_date: pd.DataFrame,
    dim_product: pd.DataFrame,
    dim_country: pd.DataFrame,
    out_path: Path,
) -> None:
    """Render Page 1: Executive Sales Overview."""
    df = fact.merge(dim_date[["DateKey", "YearMonth", "YearMonthSort", "DayOfWeek", "DayOfWeekNumber", "Quarter"]], on="DateKey")
    df = df.merge(dim_product[["StockCode", "Description"]], on="StockCode")
    df = df.merge(dim_country[["CountryKey", "Country"]], on="CountryKey")

    total_rev = df["TotalPrice"].sum()
    total_orders = df["Invoice"].nunique()
    total_cust = df.loc[df["IsIdentifiedCustomer"], "CustomerKey"].nunique()
    total_qty = df["Quantity"].sum()
    aov = total_rev / total_orders

    fig = plt.figure(figsize=(16, 9), dpi=150)
    _draw_header(
        fig,
        "Executive Sales Overview",
        "Online Retail II (Dec 1, 2009 – Dec 9, 2010)  |  Clean Merchandise Revenue (Power BI Blueprint Preview)",
        ["Date Range", "Country", "Product"],
    )
    _draw_kpi_row(
        fig,
        [
            ("Total Revenue", f"£{total_rev:,.0f}", "Excl. cancellations & fees"),
            ("Total Orders", f"{total_orders:,}", "Distinct completed invoices"),
            ("Total Customers", f"{total_cust:,}", "Identified accounts (excl. Guest)"),
            ("Total Quantity", f"{total_qty:,}", f"Units across {df['StockCode'].nunique():,} SKUs"),
            ("Average Order Value", f"£{aov:,.2f}", "Revenue per invoice"),
        ],
    )

    gs = gridspec.GridSpec(2, 3, figure=fig, left=0.145, right=0.975, top=0.73, bottom=0.08, hspace=0.44, wspace=0.48)

    # 1. Monthly Revenue Trend
    ax1 = fig.add_subplot(gs[0, :2])
    m = df.groupby(["YearMonthSort", "YearMonth"], as_index=False).agg(rev=("TotalPrice", "sum")).sort_values("YearMonthSort")
    m["Label"] = m["YearMonth"].apply(lambda x: x + "*" if x == "2010-12" else x)
    ax1.plot(m["Label"], m["rev"], marker="o", linewidth=2.4, color=THEME["navy"])
    ax1.fill_between(range(len(m)), m["rev"], alpha=0.1, color=THEME["blue"])
    for i, val in enumerate(m["rev"]):
        ax1.text(i, val + 35000, f"£{val/1e6:.2f}M" if val >= 1e6 else f"£{val/1e3:.0f}K", ha="center", fontsize=7.8, fontweight="bold", color=THEME["navy"])
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    ax1.set_ylim(0, m["rev"].max() * 1.18)
    ax1.tick_params(axis="x", rotation=25)
    _style_card_ax(ax1, "Monthly Revenue Trend (*2010-12 covers Dec 1–9 only)")
    ax1.grid(axis="y", color="#E2E8F0", linestyle="--", linewidth=0.6)
    ax1.grid(axis="x", visible=False)

    # 2. Revenue by Weekday
    ax2 = fig.add_subplot(gs[0, 2])
    wd = df.groupby(["DayOfWeekNumber", "DayOfWeek"], as_index=False)["TotalPrice"].sum().sort_values("DayOfWeekNumber")
    wd_colors = [THEME["coral"] if d == "Saturday" else THEME["teal"] for d in wd["DayOfWeek"]]
    ax2.bar(wd["DayOfWeek"].str.slice(0, 3), wd["TotalPrice"], color=wd_colors, width=0.6)
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    _style_card_ax(ax2, "Revenue by Weekday (Sat = 1 Day Only)")
    ax2.grid(axis="y", color="#E2E8F0", linestyle="--", linewidth=0.6)
    ax2.grid(axis="x", visible=False)

    # 3. Top 10 Products by Revenue
    ax3 = fig.add_subplot(gs[1, 0])
    tp = df.groupby("Description", as_index=False)["TotalPrice"].sum().nlargest(10, "TotalPrice").iloc[::-1]
    ax3.barh(tp["Description"].str.slice(0, 23), tp["TotalPrice"], color=THEME["navy"])
    ax3.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    _style_card_ax(ax3, "Top 10 Merchandise Products")

    # 4. Top International Countries (plus UK callout)
    ax4 = fig.add_subplot(gs[1, 1])
    tc = df.groupby("Country", as_index=False)["TotalPrice"].sum().nlargest(8, "TotalPrice").iloc[::-1]
    c_cols = [THEME["navy"] if c == "United Kingdom" else THEME["blue"] for c in tc["Country"]]
    ax4.barh(tc["Country"], tc["TotalPrice"], color=c_cols)
    ax4.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    ax4.xaxis.set_major_locator(mtick.MaxNLocator(4))
    _style_card_ax(ax4, "Top 8 Countries by Revenue")

    # 5. Quarterly Performance Summary Table
    ax5 = fig.add_subplot(gs[1, 2])
    ax5.axis("off")
    ax5.set_title("Quarterly Performance Summary", loc="left", fontsize=11.5, fontweight="bold", color=THEME["text"], pad=10)
    q = df.groupby("Quarter", as_index=False).agg(Rev=("TotalPrice", "sum"), Ord=("Invoice", "nunique"), Days=("DateKey", "nunique"))
    q["AOV"] = q["Rev"] / q["Ord"]
    rows = [[r["Quarter"], f"£{r['Rev']:,.0f}", f"{int(r['Ord']):,}", f"£{r['AOV']:,.0f}", f"{int(r['Days'])}d"] for _, r in q.iterrows()]
    tbl = ax5.table(cellText=rows, colLabels=["Quarter", "Revenue", "Orders", "AOV", "Days"], loc="center", cellLoc="center")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.5)
    tbl.scale(1.0, 1.8)
    for (r_i, c_i), cell in tbl.get_celld().items():
        cell.set_edgecolor("#E2E8F0")
        if r_i == 0:
            cell.set_facecolor(THEME["navy"])
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor("#FFFFFF" if r_i % 2 == 1 else "#F8FAFC")

    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def render_page2_customer_segmentation(dim_customer: pd.DataFrame, out_path: Path) -> None:
    """Render Page 2: Customer Segmentation & Behavior."""
    rfm = dim_customer[dim_customer["IsIdentifiedCustomer"]].copy()
    total_cust = len(rfm)
    champs = int((rfm["Segment"] == "Champions").sum())
    loyal = int((rfm["Segment"] == "Loyal Customers").sum())
    at_risk = int(rfm["Segment"].isin(["At Risk", "Cannot Lose Them"]).sum())
    cust_rev = rfm["Monetary"].sum()

    fig = plt.figure(figsize=(16, 9), dpi=150)
    _draw_header(
        fig,
        "Customer Segmentation & Retention Analytics",
        "10-Segment RFM Model (Reference Date: 2010-12-10  |  4,285 Identified Customers)",
        ["Segment", "Primary Country", "RFM Score"],
    )
    _draw_kpi_row(
        fig,
        [
            ("Identified Customers", f"{total_cust:,}", "Excl. Guest (-1) transactions"),
            ("Champions", f"{champs:,}", f"{champs/total_cust:.1%} of base | 65.1% of rev"),
            ("Loyal Customers", f"{loyal:,}", f"{loyal/total_cust:.1%} of base | £1.20M rev"),
            ("At-Risk + Cannot Lose", f"{at_risk:,}", "667 At Risk + 218 Cannot Lose"),
            ("Identified Revenue", f"£{cust_rev:,.0f}", "88.1% of storewide revenue"),
        ],
    )

    gs = gridspec.GridSpec(2, 3, figure=fig, left=0.155, right=0.975, top=0.73, bottom=0.07, hspace=0.46, wspace=0.56)

    seg = (
        rfm.groupby("Segment", as_index=False)
        .agg(Count=("CustomerKey", "count"), Rev=("Monetary", "sum"), AvgMon=("Monetary", "mean"), AvgRec=("Recency", "mean"), AvgFreq=("Frequency", "mean"))
        .sort_values("Rev", ascending=False)
    )

    # 1. Donut Chart: Customer Share
    ax1 = fig.add_subplot(gs[0, 0])
    top_segs = seg.head(6)
    other_cnt = seg.iloc[6:]["Count"].sum()
    pie_labels = list(top_segs["Segment"]) + ["Other (4 Segments)"]
    pie_vals = list(top_segs["Count"]) + [other_cnt]
    colors = [THEME["navy"], THEME["teal"], THEME["coral"], THEME["amber"], THEME["purple"], THEME["blue"], THEME["slate"]]
    ax1.pie(pie_vals, labels=None, colors=colors, startangle=90, wedgeprops=dict(width=0.42, edgecolor="white"), autopct="%1.1f%%", pctdistance=0.79, textprops={"fontsize": 7.5, "color": "white", "fontweight": "bold"})
    ax1.legend(pie_labels, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=2, fontsize=7.0, frameon=False)
    ax1.set_title("Customer Distribution by Segment", loc="left", fontsize=11.5, fontweight="bold", color=THEME["text"])

    # 2. Revenue Contribution by Segment
    ax2 = fig.add_subplot(gs[0, 1])
    s_rev = seg.iloc[::-1]
    ax2.barh(s_rev["Segment"], s_rev["Rev"], color=THEME["navy"])
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    _style_card_ax(ax2, "Revenue Contribution by Segment (£)")

    # 3. Recency vs Frequency Scatter
    ax3 = fig.add_subplot(gs[0, 2])
    seg_palette = {"Champions": THEME["navy"], "Loyal Customers": THEME["teal"], "Cannot Lose Them": THEME["coral"], "At Risk": THEME["amber"]}
    for sname in ["At Risk", "Cannot Lose Them", "Loyal Customers", "Champions"]:
        sub = rfm[rfm["Segment"] == sname]
        ax3.scatter(sub["Recency"], sub["Frequency"], s=14, alpha=0.65, color=seg_palette[sname], label=sname)
    ax3.set_yscale("log")
    ax3.legend(fontsize=7.5, loc="upper right", frameon=True)
    ax3.set_xlabel("Recency (Days)")
    ax3.set_ylabel("Frequency (Log)")
    _style_card_ax(ax3, "Recency vs. Frequency (Key Tiers)")

    # 4. Avg Monetary by Segment
    ax4 = fig.add_subplot(gs[1, 0])
    s_avg = seg.sort_values("AvgMon", ascending=True)
    bar_cols = [THEME["coral"] if s == "Cannot Lose Them" else THEME["teal"] for s in s_avg["Segment"]]
    ax4.barh(s_avg["Segment"], s_avg["AvgMon"], color=bar_cols)
    ax4.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    _style_card_ax(ax4, "Avg Monetary Value per Customer (£)")

    # 5. Segment Matrix & Top Customers Table
    ax5 = fig.add_subplot(gs[1, 1:])
    ax5.axis("off")
    ax5.set_title("Top 8 High-Value Customers & Segment Profile", loc="left", fontsize=11.5, fontweight="bold", color=THEME["text"], pad=10)
    top_cust = rfm.nlargest(8, "Monetary")[["CustomerIDLabel", "PrimaryCountry", "Segment", "Recency", "Frequency", "Monetary"]]
    rows = [[r["CustomerIDLabel"], r["PrimaryCountry"], r["Segment"], f"{int(r['Recency'])}d", f"{int(r['Frequency'])}", f"£{r['Monetary']:,.2f}"] for _, r in top_cust.iterrows()]
    tbl = ax5.table(cellText=rows, colLabels=["Customer ID", "Country", "Segment", "Recency", "Orders", "Total Spend"], loc="center", cellLoc="center")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.5)
    tbl.scale(1.0, 1.55)
    for (r_i, c_i), cell in tbl.get_celld().items():
        cell.set_edgecolor("#E2E8F0")
        if r_i == 0:
            cell.set_facecolor(THEME["navy"])
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor("#FFFFFF" if r_i % 2 == 1 else "#F8FAFC")

    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def render_page3_product_geography(
    fact: pd.DataFrame,
    dim_product: pd.DataFrame,
    dim_country: pd.DataFrame,
    out_path: Path,
) -> None:
    """Render Page 3: Product & Geographical Performance."""
    df = fact.merge(dim_product[["StockCode", "Description"]], on="StockCode")
    df = df.merge(dim_country[["CountryKey", "Country", "RegionGroup"]], on="CountryKey")

    total_skus = dim_product["StockCode"].nunique()
    total_countries = dim_country["IsSpecified"].sum()
    top_prod_rev = dim_product["TotalRevenue"].max()
    top_ctry_rev = df.groupby("Country")["TotalPrice"].sum().max()

    fig = plt.figure(figsize=(16, 9), dpi=150)
    _draw_header(
        fig,
        "Product & Geographical Performance",
        "Merchandise SKU Drivers, Volume Leaders & Regional Market Concentration",
        ["Country", "Product", "Date Range"],
    )
    _draw_kpi_row(
        fig,
        [
            ("Total Products Sold", f"{total_skus:,}", "Unique merchandise SKUs"),
            ("Active Countries", f"{int(total_countries)}", "39 named + 1 Unspecified"),
            ("Top Product Revenue", f"£{top_prod_rev:,.0f}", "Regency Cakestand 3 Tier"),
            ("Top Country Revenue", f"£{top_ctry_rev:,.0f}", "United Kingdom (86.2% share)"),
        ],
    )

    gs = gridspec.GridSpec(2, 3, figure=fig, left=0.145, right=0.975, top=0.73, bottom=0.08, hspace=0.42, wspace=0.62)

    prod_agg = df.groupby(["StockCode", "Description"], as_index=False).agg(Rev=("TotalPrice", "sum"), Qty=("Quantity", "sum"))

    # 1. Top 10 Products by Revenue
    ax1 = fig.add_subplot(gs[0, 0])
    p_rev = prod_agg.nlargest(10, "Rev").iloc[::-1]
    ax1.barh(p_rev["Description"].str.slice(0, 22), p_rev["Rev"], color=THEME["navy"])
    ax1.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    _style_card_ax(ax1, "Top 10 Products by Revenue")

    # 2. Top 10 Products by Quantity
    ax2 = fig.add_subplot(gs[0, 1])
    p_qty = prod_agg.nlargest(10, "Qty").iloc[::-1]
    ax2.barh(p_qty["Description"].str.slice(0, 22), p_qty["Qty"], color=THEME["teal"])
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{x/1000:.0f}K"))
    _style_card_ax(ax2, "Top 10 Products by Quantity Sold")

    # 3. International Revenue by Country
    ax3 = fig.add_subplot(gs[0, 2])
    intl = df[df["RegionGroup"] == "International"].groupby("Country", as_index=False)["TotalPrice"].sum().nlargest(10, "TotalPrice").iloc[::-1]
    ax3.barh(intl["Country"], intl["TotalPrice"], color=THEME["blue"])
    ax3.xaxis.set_major_formatter(mtick.FuncFormatter(_fmt_gbp))
    _style_card_ax(ax3, "Top 10 International Markets (Excl. UK)")

    # 4. Orders by Country (International)
    ax4 = fig.add_subplot(gs[1, 0])
    ctry_ord = df[df["RegionGroup"] == "International"].groupby("Country", as_index=False)["Invoice"].nunique().nlargest(10, "Invoice").iloc[::-1]
    ax4.barh(ctry_ord["Country"], ctry_ord["Invoice"], color=THEME["amber"])
    _style_card_ax(ax4, "Top 10 International Markets by Orders")

    # 5. Country-Level Sales Matrix
    ax5 = fig.add_subplot(gs[1, 1:])
    ax5.axis("off")
    ax5.set_title("Country-Level Sales Performance Matrix (Top 8 Markets)", loc="left", fontsize=11.5, fontweight="bold", color=THEME["text"], pad=10)
    cm = df.groupby("Country", as_index=False).agg(
        Rev=("TotalPrice", "sum"),
        Ord=("Invoice", "nunique"),
        Cust=("CustomerKey", lambda s: s[s != -1].nunique()),
    ).nlargest(8, "Rev")
    total_store_rev = df["TotalPrice"].sum()
    rows = [
        [r["Country"], f"£{r['Rev']:,.0f}", f"{r['Rev']/total_store_rev:.1%}", f"{int(r['Ord']):,}", f"{int(r['Cust']):,}", f"£{r['Rev']/r['Ord']:,.0f}"]
        for _, r in cm.iterrows()
    ]
    tbl = ax5.table(cellText=rows, colLabels=["Country", "Revenue", "Rev Share", "Orders", "Customers", "AOV"], loc="center", cellLoc="center")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.5)
    tbl.scale(1.0, 1.55)
    for (r_i, c_i), cell in tbl.get_celld().items():
        cell.set_edgecolor("#E2E8F0")
        if r_i == 0:
            cell.set_facecolor(THEME["navy"])
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor("#FFFFFF" if r_i % 2 == 1 else "#F8FAFC")

    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def render_all_previews(
    pbi_data_dir: Path = DEFAULT_PBI_DATA_DIR,
    dashboard_dir: Path = DEFAULT_DASHBOARD_DIR,
) -> list[str]:
    """Load Power BI star-schema CSVs and render all 3 dashboard page previews."""
    fact = pd.read_csv(pbi_data_dir / "fact_sales.csv")
    dim_date = pd.read_csv(pbi_data_dir / "dim_date.csv")
    dim_product = pd.read_csv(pbi_data_dir / "dim_product.csv")
    dim_country = pd.read_csv(pbi_data_dir / "dim_country.csv")
    dim_customer = pd.read_csv(pbi_data_dir / "dim_customer.csv")

    dashboard_dir.mkdir(parents=True, exist_ok=True)
    p1 = dashboard_dir / "sales_overview.png"
    p2 = dashboard_dir / "customer_segmentation.png"
    p3 = dashboard_dir / "product_geography.png"

    render_page1_sales_overview(fact, dim_date, dim_product, dim_country, p1)
    render_page2_customer_segmentation(dim_customer, p2)
    render_page3_product_geography(fact, dim_product, dim_country, p3)
    return [p1.name, p2.name, p3.name]


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Power BI dashboard design previews.")
    parser.add_argument("--pbi-data-dir", type=Path, default=DEFAULT_PBI_DATA_DIR)
    parser.add_argument("--dashboard-dir", type=Path, default=DEFAULT_DASHBOARD_DIR)
    args = parser.parse_args()
    files = render_all_previews(args.pbi_data_dir, args.dashboard_dir)
    print("Dashboard previews rendered:", files)


if __name__ == "__main__":
    main()
