"""Comprehensive Exploratory Data Analysis (EDA) and chart generation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

from scripts.data_validation import NON_PRODUCT_STOCKCODES


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEAN_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_retail_data.csv"
DEFAULT_CANCELLED_PATH = PROJECT_ROOT / "data" / "processed" / "cancelled_orders.csv"
DEFAULT_CHARTS_DIR = PROJECT_ROOT / "outputs" / "eda_charts"
DEFAULT_METRICS_PATH = PROJECT_ROOT / "outputs" / "eda_summary.json"

# Executive BI Palette (matches Power BI theme.json)
PALETTE = {
    "navy": "#0F2942",
    "blue": "#1F5A8A",
    "teal": "#0D9488",
    "amber": "#D97706",
    "coral": "#DC2626",
    "slate": "#64748B",
    "light_gray": "#E2E8F0",
    "bg": "#FFFFFF",
}


def configure_plot_style() -> None:
    """Apply clean, publication-grade matplotlib/seaborn styling."""
    sns.set_theme(style="whitegrid")
    plt.rcParams.update(
        {
            "figure.facecolor": PALETTE["bg"],
            "axes.facecolor": PALETTE["bg"],
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.alpha": 0.7,
            "font.family": "sans-serif",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
        }
    )


def load_processed_data(
    clean_path: Path = DEFAULT_CLEAN_PATH,
    cancelled_path: Path = DEFAULT_CANCELLED_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load cleaned sales and separated cancellation datasets."""
    df_clean = pd.read_csv(clean_path, parse_dates=["InvoiceDate"])
    df_clean["Customer ID"] = pd.to_numeric(df_clean["Customer ID"], errors="coerce").astype("Int64")

    df_cancelled = pd.read_csv(cancelled_path, parse_dates=["InvoiceDate"])
    df_cancelled["Customer ID"] = pd.to_numeric(df_cancelled["Customer ID"], errors="coerce").astype("Int64")
    return df_clean, df_cancelled


def compute_sales_performance(df: pd.DataFrame) -> dict[str, Any]:
    """Compute overall KPIs, monthly, quarterly, yearly, and MoM growth metrics."""
    total_revenue = float(df["TotalPrice"].sum())
    total_orders = int(df["Invoice"].nunique())
    total_quantity = int(df["Quantity"].sum())
    total_rows = int(len(df))
    aov = total_revenue / total_orders if total_orders else 0.0

    # Monthly aggregation
    df_m = df.copy()
    df_m["YearMonth"] = df_m["InvoiceDate"].dt.to_period("M")
    df_m["DateOnly"] = df_m["InvoiceDate"].dt.date
    monthly = (
        df_m.groupby("YearMonth")
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("Invoice", "nunique"),
            quantity=("Quantity", "sum"),
            active_days=("DateOnly", "nunique"),
        )
        .sort_index()
    )
    monthly["mom_growth_pct"] = monthly["revenue"].pct_change() * 100.0
    monthly["rev_per_active_day"] = monthly["revenue"] / monthly["active_days"]
    monthly["share_pct"] = monthly["revenue"] / total_revenue * 100.0

    # Quarterly aggregation
    df_m["YearQuarter"] = df_m["InvoiceDate"].dt.to_period("Q").astype(str)
    quarterly = (
        df_m.groupby("YearQuarter")
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("Invoice", "nunique"),
            active_days=("DateOnly", "nunique"),
        )
    )
    quarterly["rev_per_active_day"] = quarterly["revenue"] / quarterly["active_days"]

    # Yearly breakdown (2009 Dec only vs 2010 Jan-Dec 9)
    df_m["Year"] = df_m["InvoiceDate"].dt.year
    yearly = df_m.groupby("Year").agg(
        revenue=("TotalPrice", "sum"),
        orders=("Invoice", "nunique"),
        active_days=("DateOnly", "nunique"),
    )

    return {
        "kpis": {
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "total_quantity": total_quantity,
            "total_line_items": total_rows,
            "average_order_value": round(aov, 2),
            "date_min": str(df["InvoiceDate"].min()),
            "date_max": str(df["InvoiceDate"].max()),
        },
        "monthly": monthly,
        "quarterly": quarterly,
        "yearly": yearly,
    }


def compute_product_performance(
    df: pd.DataFrame, df_cancelled: pd.DataFrame
) -> dict[str, Any]:
    """Analyze top/bottom products, Pareto concentration, and merchandise return patterns."""
    prod = (
        df.groupby(["StockCode", "Description"], as_index=False)
        .agg(
            revenue=("TotalPrice", "sum"),
            quantity=("Quantity", "sum"),
            orders=("Invoice", "nunique"),
            avg_price=("Price", "mean"),
        )
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    total_rev = prod["revenue"].sum()
    prod["revenue_share_pct"] = prod["revenue"] / total_rev * 100.0
    prod["cum_revenue_pct"] = prod["revenue"].cumsum() / total_rev * 100.0
    prod["sku_rank"] = np.arange(1, len(prod) + 1)
    prod["sku_pct"] = prod["sku_rank"] / len(prod) * 100.0

    skus_for_50pct = int((prod["cum_revenue_pct"] <= 50.0).sum()) + 1
    skus_for_80pct = int((prod["cum_revenue_pct"] <= 80.0).sum()) + 1
    top_20pct_count = max(1, int(round(0.20 * len(prod))))
    top_20pct_rev_share = float(prod.head(top_20pct_count)["revenue"].sum() / total_rev * 100.0)

    top10_rev = prod.head(10).copy()
    top10_qty = prod.sort_values("quantity", ascending=False).head(10).copy()
    bottom10_rev = prod.sort_values(["revenue", "orders"], ascending=[True, True]).head(10).copy()
    low_perf_under_10gbp = int((prod["revenue"] < 10.0).sum())

    # Merchandise cancellations (excluding non-product codes for apples-to-apples SKU view)
    canc_merch = df_cancelled[
        ~df_cancelled["StockCode"].astype(str).str.strip().isin(NON_PRODUCT_STOCKCODES)
    ].copy()
    canc_merch["AbsReturnValue"] = (canc_merch["Quantity"].abs() * canc_merch["Price"]).fillna(0)
    canc_by_sku = (
        canc_merch.groupby("StockCode", as_index=False)
        .agg(
            return_value=("AbsReturnValue", "sum"),
            return_qty=("Quantity", lambda s: int(s.abs().sum())),
            return_invoices=("Invoice", "nunique"),
            canc_desc=("Description", "first"),
        )
        .merge(prod[["StockCode", "Description", "revenue", "quantity"]], on="StockCode", how="left")
    )
    canc_by_sku["ProductLabel"] = canc_by_sku["Description"].fillna(canc_by_sku["canc_desc"]).fillna(canc_by_sku["StockCode"])
    canc_by_sku["return_rate_pct"] = np.where(
        canc_by_sku["revenue"] > 0,
        canc_by_sku["return_value"] / canc_by_sku["revenue"] * 100.0,
        np.nan,
    )
    top10_returns = canc_by_sku.sort_values("return_value", ascending=False).head(10).copy()

    return {
        "total_skus": int(len(prod)),
        "skus_for_50pct_rev": skus_for_50pct,
        "skus_for_80pct_rev": skus_for_80pct,
        "top_20pct_sku_rev_share": round(top_20pct_rev_share, 2),
        "low_perf_under_10gbp": low_perf_under_10gbp,
        "product_table": prod,
        "top10_rev": top10_rev,
        "top10_qty": top10_qty,
        "bottom10_rev": bottom10_rev,
        "top10_returns": top10_returns,
        "total_merch_return_value": round(float(canc_merch["AbsReturnValue"].sum()), 2),
        "total_merch_return_units": int(canc_merch["Quantity"].abs().sum()),
    }


def compute_geographical_performance(df: pd.DataFrame) -> dict[str, Any]:
    """Compute country-level revenue, orders, customers, and UK vs. international share."""
    country = (
        df.groupby("Country", as_index=False)
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("Invoice", "nunique"),
            quantity=("Quantity", "sum"),
            identified_customers=("Customer ID", lambda s: int(s.dropna().nunique())),
        )
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    total_rev = country["revenue"].sum()
    total_orders = country["orders"].sum()
    country["revenue_share_pct"] = country["revenue"] / total_rev * 100.0
    country["order_share_pct"] = country["orders"] / total_orders * 100.0
    country["aov"] = country["revenue"] / country["orders"]

    uk_row = country[country["Country"] == "United Kingdom"].iloc[0]
    intl_rev = float(total_rev - uk_row["revenue"])
    intl_orders = int(total_orders - uk_row["orders"])

    return {
        "total_countries": int(len(country)),
        "uk_revenue": round(float(uk_row["revenue"]), 2),
        "uk_revenue_share_pct": round(float(uk_row["revenue_share_pct"]), 2),
        "uk_orders": int(uk_row["orders"]),
        "uk_customers": int(uk_row["identified_customers"]),
        "intl_revenue": round(intl_rev, 2),
        "intl_revenue_share_pct": round(intl_rev / total_rev * 100.0, 2),
        "intl_orders": intl_orders,
        "country_table": country,
    }


def compute_customer_behavior(df: pd.DataFrame) -> dict[str, Any]:
    """Analyze identified vs. guest orders, repeat buyers, frequency, and spend Pareto."""
    total_rev = float(df["TotalPrice"].sum())
    id_df = df[df["IsIdentifiedCustomer"]].copy()
    guest_df = df[~df["IsIdentifiedCustomer"]].copy()

    cust = (
        id_df.groupby("Customer ID", as_index=False)
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("Invoice", "nunique"),
            quantity=("Quantity", "sum"),
            skus_bought=("StockCode", "nunique"),
        )
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    cust["aov"] = cust["revenue"] / cust["orders"]
    cust["is_repeat"] = cust["orders"] > 1

    n_cust = len(cust)
    id_rev = float(cust["revenue"].sum())
    repeat_cust = cust[cust["is_repeat"]]
    one_time_cust = cust[~cust["is_repeat"]]

    top10_pct_n = max(1, int(round(0.10 * n_cust)))
    top20_pct_n = max(1, int(round(0.20 * n_cust)))
    top10_pct_share = float(cust.head(top10_pct_n)["revenue"].sum() / id_rev * 100.0)
    top20_pct_share = float(cust.head(top20_pct_n)["revenue"].sum() / id_rev * 100.0)

    # Frequency buckets
    bins = [0, 1, 2, 5, 10, 10_000]
    labels = ["1 order", "2 orders", "3-5 orders", "6-10 orders", "11+ orders"]
    cust["freq_bucket"] = pd.cut(cust["orders"], bins=bins, labels=labels)
    freq_summary = cust.groupby("freq_bucket", observed=False).agg(
        customers=("Customer ID", "count"),
        revenue=("revenue", "sum"),
    )
    freq_summary["cust_pct"] = freq_summary["customers"] / n_cust * 100.0
    freq_summary["rev_pct"] = freq_summary["revenue"] / id_rev * 100.0

    return {
        "identified_customers": int(n_cust),
        "identified_revenue": round(id_rev, 2),
        "identified_revenue_share_pct": round(id_rev / total_rev * 100.0, 2),
        "guest_line_items": int(len(guest_df)),
        "guest_orders": int(guest_df["Invoice"].nunique()),
        "guest_revenue": round(float(guest_df["TotalPrice"].sum()), 2),
        "avg_customer_spend": round(float(cust["revenue"].mean()), 2),
        "median_customer_spend": round(float(cust["revenue"].median()), 2),
        "avg_purchase_frequency": round(float(cust["orders"].mean()), 2),
        "median_purchase_frequency": round(float(cust["orders"].median()), 2),
        "repeat_customers": int(len(repeat_cust)),
        "repeat_customer_pct": round(len(repeat_cust) / n_cust * 100.0, 2),
        "repeat_revenue": round(float(repeat_cust["revenue"].sum()), 2),
        "repeat_revenue_pct": round(float(repeat_cust["revenue"].sum() / id_rev * 100.0), 2),
        "one_time_customers": int(len(one_time_cust)),
        "one_time_customer_pct": round(len(one_time_cust) / n_cust * 100.0, 2),
        "one_time_revenue_pct": round(float(one_time_cust["revenue"].sum() / id_rev * 100.0), 2),
        "top_10pct_customer_rev_share": round(top10_pct_share, 2),
        "top_20pct_customer_rev_share": round(top20_pct_share, 2),
        "freq_summary": freq_summary,
        "customer_table": cust,
    }


def compute_time_patterns(df: pd.DataFrame) -> dict[str, Any]:
    """Analyze weekday revenue, daily trends, operating days, and gaps."""
    df_t = df.copy()
    df_t["DateOnly"] = df_t["InvoiceDate"].dt.date
    df_t["DayOfWeek"] = df_t["InvoiceDate"].dt.day_name()

    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday = (
        df_t.groupby("DayOfWeek")
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("Invoice", "nunique"),
            active_dates=("DateOnly", "nunique"),
        )
        .reindex(day_order)
    )
    weekday["avg_rev_per_operating_day"] = weekday["revenue"] / weekday["active_dates"]

    daily = (
        df_t.groupby("DateOnly")
        .agg(
            revenue=("TotalPrice", "sum"),
            orders=("Invoice", "nunique"),
            quantity=("Quantity", "sum"),
        )
    )
    daily.index = pd.to_datetime(daily.index)
    full_range = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    missing_dates = full_range.difference(daily.index)
    non_saturday_gaps = [d.strftime("%Y-%m-%d (%a)") for d in missing_dates if d.day_name() != "Saturday"]

    peak_day = daily["revenue"].idxmax()
    peak_day_rev = float(daily["revenue"].max())

    return {
        "weekday": weekday,
        "daily": daily,
        "total_calendar_days": int(len(full_range)),
        "active_trading_days": int(len(daily)),
        "inactive_days": int(len(missing_dates)),
        "non_saturday_inactive_dates": non_saturday_gaps,
        "peak_day": peak_day.strftime("%Y-%m-%d (%A)"),
        "peak_day_revenue": round(peak_day_rev, 2),
    }


def _gbp_formatter(x: float, _pos: int) -> str:
    if abs(x) >= 1_000_000:
        return f"£{x / 1_000_000:.2f}M"
    if abs(x) >= 1_000:
        return f"£{x / 1_000:.0f}K"
    return f"£{x:.0f}"


def generate_charts(
    sales: dict[str, Any],
    products: dict[str, Any],
    geo: dict[str, Any],
    customers: dict[str, Any],
    time_stats: dict[str, Any],
    charts_dir: Path,
) -> list[str]:
    """Create all 7 analytical EDA charts and save to outputs/eda_charts/."""
    configure_plot_style()
    charts_dir.mkdir(parents=True, exist_ok=True)
    saved_files: list[str] = []

    # 1. Monthly Revenue & MoM Growth
    monthly = sales["monthly"].copy()
    labels = [str(p) + ("*" if str(p) == "2010-12" else "") for p in monthly.index]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), gridspec_kw={"height_ratios": [1.5, 1]}, sharex=True)
    ax1.plot(labels, monthly["revenue"], marker="o", linewidth=2.5, color=PALETTE["navy"])
    ax1.fill_between(range(len(labels)), monthly["revenue"], alpha=0.12, color=PALETTE["blue"])
    for idx, val in enumerate(monthly["revenue"]):
        ax1.annotate(f"£{val / 1e6:.2f}M" if val >= 1e6 else f"£{val / 1e3:.0f}K", (idx, val), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8, fontweight="bold")
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax1.set_title("Monthly Merchandise Revenue & Month-over-Month Growth (Dec 2009 – Dec 2010*)")
    ax1.set_ylabel("Revenue (£)")

    mom = monthly["mom_growth_pct"].fillna(0)
    bar_colors = [PALETTE["teal"] if v >= 0 else PALETTE["coral"] for v in mom]
    bar_colors[0] = PALETTE["slate"]
    ax2.bar(labels, mom, color=bar_colors, width=0.6)
    ax2.axhline(0, color="#334155", linewidth=0.9)
    for idx, val in enumerate(mom):
        if idx == 0:
            continue
        ax2.annotate(f"{val:+.1f}%", (idx, val), textcoords="offset points", xytext=(0, 4 if val >= 0 else -12), ha="center", fontsize=8)
    ax2.set_ylabel("MoM Growth (%)")
    ax2.set_xlabel("Invoice Month (*2010-12 covers Dec 1–9 only)")
    plt.xticks(rotation=35)
    plt.tight_layout()
    p1 = charts_dir / "01_monthly_revenue_and_mom_growth.png"
    fig.savefig(p1, dpi=180)
    plt.close(fig)
    saved_files.append(p1.name)

    # 2. Quarterly Revenue & Daily Run-Rate by Month
    quarterly = sales["quarterly"].copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    q_colors = [PALETTE["slate"], PALETTE["blue"], PALETTE["blue"], PALETTE["teal"], PALETTE["amber"]]
    bars = ax1.bar(quarterly.index, quarterly["revenue"], color=q_colors[: len(quarterly)], width=0.55)
    for bar, (_, row) in zip(bars, quarterly.iterrows()):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"£{row['revenue']/1e6:.2f}M\n({int(row['active_days'])}d)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax1.set_title("Quarterly Revenue (Annotated with Active Trading Days)")
    ax1.set_ylabel("Revenue (£)")
    ax1.set_ylim(0, quarterly["revenue"].max() * 1.18)

    ax2.bar(labels, monthly["rev_per_active_day"], color=PALETTE["teal"], width=0.6)
    for idx, val in enumerate(monthly["rev_per_active_day"]):
        ax2.text(idx, val, f"£{val/1e3:.1f}K", ha="center", va="bottom", fontsize=7.5, rotation=0)
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax2.set_title("Average Revenue per Active Trading Day (Controls for Partial Dec 2010)")
    ax2.set_ylabel("Daily Run-Rate (£/day)")
    ax2.set_ylim(0, monthly["rev_per_active_day"].max() * 1.15)
    ax2.tick_params(axis="x", rotation=40)
    plt.tight_layout()
    p2 = charts_dir / "02_quarterly_and_seasonal_revenue.png"
    fig.savefig(p2, dpi=180)
    plt.close(fig)
    saved_files.append(p2.name)

    # 3. Top 10 Products by Revenue & Quantity
    top_rev = products["top10_rev"].iloc[::-1]
    top_qty = products["top10_qty"].iloc[::-1]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    ax1.barh(top_rev["Description"].str.slice(0, 34), top_rev["revenue"], color=PALETTE["navy"])
    for idx, val in enumerate(top_rev["revenue"]):
        ax1.text(val + 1500, idx, f"£{val:,.0f}", va="center", fontsize=8.5)
    ax1.xaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax1.set_xlim(0, top_rev["revenue"].max() * 1.18)
    ax1.set_title("Top 10 Merchandise Products by Revenue")
    ax1.set_xlabel("Revenue (£)")

    ax2.barh(top_qty["Description"].str.slice(0, 34), top_qty["quantity"], color=PALETTE["teal"])
    for idx, val in enumerate(top_qty["quantity"]):
        ax2.text(val + 800, idx, f"{int(val):,}", va="center", fontsize=8.5)
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{x/1000:.0f}K"))
    ax2.set_xlim(0, top_qty["quantity"].max() * 1.18)
    ax2.set_title("Top 10 Merchandise Products by Units Sold")
    ax2.set_xlabel("Units Sold")
    plt.tight_layout()
    p3 = charts_dir / "03_top_products_revenue_and_quantity.png"
    fig.savefig(p3, dpi=180)
    plt.close(fig)
    saved_files.append(p3.name)

    # 4. Product Pareto Concentration & Top Merchandise Returns
    prod_df = products["product_table"]
    top_ret = products["top10_returns"].iloc[::-1]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5))
    ax1.plot(prod_df["sku_pct"], prod_df["cum_revenue_pct"], color=PALETTE["blue"], linewidth=2.5)
    ax1.axhline(80, color=PALETTE["coral"], linestyle="--", linewidth=1.2, label="80% Revenue Threshold")
    pct_80_skus = products["skus_for_80pct_rev"] / products["total_skus"] * 100.0
    ax1.axvline(pct_80_skus, color=PALETTE["amber"], linestyle="--", linewidth=1.2, label=f"{pct_80_skus:.1f}% of SKUs ({products['skus_for_80pct_rev']:,})")
    ax1.set_title("Product Revenue Concentration (Pareto Curve)")
    ax1.set_xlabel("Cumulative % of Active SKUs (Ranked by Revenue)")
    ax1.set_ylabel("Cumulative % of Merchandise Revenue")
    ax1.legend(loc="lower right", frameon=True)

    ax2.barh(top_ret["ProductLabel"].str.slice(0, 32), top_ret["return_value"], color=PALETTE["coral"])
    for idx, val in enumerate(top_ret["return_value"]):
        ax2.text(val + 250, idx, f"£{val:,.0f}", va="center", fontsize=8.5)
    ax2.xaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax2.set_xlim(0, top_ret["return_value"].max() * 1.2)
    ax2.set_title("Top 10 Merchandise SKUs by Cancelled/Returned Value")
    ax2.set_xlabel("Cancelled Value (£)")
    plt.tight_layout()
    p4 = charts_dir / "04_product_pareto_and_returns.png"
    fig.savefig(p4, dpi=180)
    plt.close(fig)
    saved_files.append(p4.name)

    # 5. Geographical Performance (Top 10 International Countries + UK share callout)
    ctry = geo["country_table"]
    intl_top10 = ctry[ctry["Country"] != "United Kingdom"].head(10).iloc[::-1]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5))
    ax1.barh(intl_top10["Country"], intl_top10["revenue"], color=PALETTE["blue"])
    for idx, val in enumerate(intl_top10["revenue"]):
        ax1.text(val + 4000, idx, f"£{val:,.0f}", va="center", fontsize=8.5)
    ax1.xaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax1.set_xlim(0, intl_top10["revenue"].max() * 1.22)
    ax1.set_title(f"Top 10 International Markets by Revenue (UK = {geo['uk_revenue_share_pct']:.1f}% of Total)")
    ax1.set_xlabel("Revenue (£)")

    ax2.barh(intl_top10["Country"], intl_top10["orders"], color=PALETTE["teal"])
    for idx, (_, row) in enumerate(intl_top10.iterrows()):
        ax2.text(row["orders"] + 5, idx, f"{int(row['orders']):,} orders ({int(row['identified_customers']):,} cust)", va="center", fontsize=8)
    ax2.set_xlim(0, intl_top10["orders"].max() * 1.38)
    ax2.set_title("Top 10 International Markets: Orders & Identified Customers")
    ax2.set_xlabel("Unique Orders")
    plt.tight_layout()
    p5 = charts_dir / "05_geographical_performance.png"
    fig.savefig(p5, dpi=180)
    plt.close(fig)
    saved_files.append(p5.name)

    # 6. Customer Behavior: Purchase Frequency Share & Spend Distribution
    freq_df = customers["freq_summary"]
    cust_df = customers["customer_table"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    x = np.arange(len(freq_df))
    width = 0.38
    ax1.bar(x - width / 2, freq_df["cust_pct"], width, label="% of Identified Customers", color=PALETTE["blue"])
    ax1.bar(x + width / 2, freq_df["rev_pct"], width, label="% of Identified Revenue", color=PALETTE["amber"])
    ax1.set_xticks(x)
    ax1.set_xticklabels(freq_df.index, rotation=20)
    for i, (cp, rp) in enumerate(zip(freq_df["cust_pct"], freq_df["rev_pct"])):
        ax1.text(i - width / 2, cp + 0.6, f"{cp:.1f}%", ha="center", fontsize=7.5)
        ax1.text(i + width / 2, rp + 0.6, f"{rp:.1f}%", ha="center", fontsize=7.5)
    ax1.set_ylabel("Share (%)")
    ax1.set_ylim(0, max(freq_df["cust_pct"].max(), freq_df["rev_pct"].max()) * 1.18)
    ax1.set_title("Customer Purchase Frequency vs. Revenue Contribution")
    ax1.legend(frameon=True)

    log_spend = np.log10(cust_df["revenue"].clip(lower=1))
    ax2.hist(log_spend, bins=30, color=PALETTE["teal"], edgecolor="white", alpha=0.9)
    med_val = customers["median_customer_spend"]
    mean_val = customers["avg_customer_spend"]
    ax2.axvline(np.log10(med_val), color=PALETTE["navy"], linestyle="--", linewidth=1.8, label=f"Median: £{med_val:,.0f}")
    ax2.axvline(np.log10(mean_val), color=PALETTE["coral"], linestyle="-", linewidth=1.8, label=f"Mean: £{mean_val:,.0f}")
    ticks = [10, 100, 1000, 10000, 100000]
    ax2.set_xticks([np.log10(t) for t in ticks])
    ax2.set_xticklabels([f"£{t:,}" for t in ticks])
    ax2.set_title("Customer Spend Distribution (Log Scale)")
    ax2.set_xlabel("Total Customer Spend (£)")
    ax2.set_ylabel("Number of Customers")
    ax2.legend(frameon=True)
    plt.tight_layout()
    p6 = charts_dir / "06_customer_behavior_analysis.png"
    fig.savefig(p6, dpi=180)
    plt.close(fig)
    saved_files.append(p6.name)

    # 7. Weekday Revenue & Daily Transaction Trend
    wd = time_stats["weekday"]
    daily = time_stats["daily"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1, 1.35]})
    wd_colors = [PALETTE["coral"] if d == "Saturday" else PALETTE["navy"] for d in wd.index]
    bars = ax1.bar(wd.index, wd["revenue"], color=wd_colors, width=0.6)
    for bar, (_, row) in zip(bars, wd.iterrows()):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"£{row['revenue']/1e6:.2f}M\n({int(row['active_dates'])}d)", ha="center", va="bottom", fontsize=7.8)
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax1.set_ylim(0, wd["revenue"].max() * 1.18)
    ax1.tick_params(axis="x", rotation=30)
    ax1.set_title("Revenue by Weekday (Saturday = 1 Operating Day)")
    ax1.set_ylabel("Revenue (£)")

    ax2.plot(daily.index, daily["revenue"], color=PALETTE["blue"], linewidth=1.0, alpha=0.85)
    rolling_7 = daily["revenue"].rolling(7, min_periods=1).mean()
    ax2.plot(daily.index, rolling_7, color=PALETTE["amber"], linewidth=2.0, label="7-Trading-Day Moving Avg")
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(_gbp_formatter))
    ax2.set_title(f"Daily Merchandise Revenue Trend (Peak: {time_stats['peak_day']})")
    ax2.set_ylabel("Daily Revenue (£)")
    ax2.legend(frameon=True)
    plt.tight_layout()
    p7 = charts_dir / "07_weekday_and_daily_trends.png"
    fig.savefig(p7, dpi=180)
    plt.close(fig)
    saved_files.append(p7.name)

    return saved_files


def run_eda_pipeline(
    clean_path: Path = DEFAULT_CLEAN_PATH,
    cancelled_path: Path = DEFAULT_CANCELLED_PATH,
    charts_dir: Path = DEFAULT_CHARTS_DIR,
    metrics_path: Path = DEFAULT_METRICS_PATH,
) -> dict[str, Any]:
    """Execute all EDA computations, export charts, and save JSON summary metrics."""
    df_clean, df_cancelled = load_processed_data(clean_path, cancelled_path)
    sales = compute_sales_performance(df_clean)
    products = compute_product_performance(df_clean, df_cancelled)
    geo = compute_geographical_performance(df_clean)
    customers = compute_customer_behavior(df_clean)
    time_stats = compute_time_patterns(df_clean)

    charts = generate_charts(sales, products, geo, customers, time_stats, charts_dir)

    summary = {
        "kpis": sales["kpis"],
        "monthly": [
            {
                "month": str(idx),
                "revenue": round(float(r["revenue"]), 2),
                "orders": int(r["orders"]),
                "quantity": int(r["quantity"]),
                "active_days": int(r["active_days"]),
                "rev_per_active_day": round(float(r["rev_per_active_day"]), 2),
                "mom_growth_pct": None if pd.isna(r["mom_growth_pct"]) else round(float(r["mom_growth_pct"]), 2),
                "share_pct": round(float(r["share_pct"]), 2),
            }
            for idx, r in sales["monthly"].iterrows()
        ],
        "quarterly": [
            {
                "quarter": str(idx),
                "revenue": round(float(r["revenue"]), 2),
                "orders": int(r["orders"]),
                "active_days": int(r["active_days"]),
                "rev_per_active_day": round(float(r["rev_per_active_day"]), 2),
            }
            for idx, r in sales["quarterly"].iterrows()
        ],
        "products": {
            "total_skus": products["total_skus"],
            "skus_for_50pct_rev": products["skus_for_50pct_rev"],
            "skus_for_80pct_rev": products["skus_for_80pct_rev"],
            "top_20pct_sku_rev_share": products["top_20pct_sku_rev_share"],
            "low_perf_under_10gbp": products["low_perf_under_10gbp"],
            "total_merch_return_value": products["total_merch_return_value"],
            "total_merch_return_units": products["total_merch_return_units"],
            "top10_by_revenue": products["top10_rev"][["StockCode", "Description", "revenue", "quantity", "orders", "revenue_share_pct"]].round(2).to_dict("records"),
            "top10_by_quantity": products["top10_qty"][["StockCode", "Description", "quantity", "revenue", "orders"]].round(2).to_dict("records"),
            "bottom10_by_revenue": products["bottom10_rev"][["StockCode", "Description", "revenue", "quantity", "orders"]].round(2).to_dict("records"),
            "top10_returns": products["top10_returns"][["StockCode", "ProductLabel", "return_value", "return_qty", "return_invoices", "return_rate_pct"]].round(2).to_dict("records"),
        },
        "geography": {
            "total_countries": geo["total_countries"],
            "uk_revenue": geo["uk_revenue"],
            "uk_revenue_share_pct": geo["uk_revenue_share_pct"],
            "uk_orders": geo["uk_orders"],
            "uk_customers": geo["uk_customers"],
            "intl_revenue": geo["intl_revenue"],
            "intl_revenue_share_pct": geo["intl_revenue_share_pct"],
            "intl_orders": geo["intl_orders"],
            "top10_countries": geo["country_table"].head(10).round(2).to_dict("records"),
        },
        "customers": {
            k: v for k, v in customers.items() if k not in {"freq_summary", "customer_table"}
        },
        "customer_frequency_buckets": customers["freq_summary"].reset_index().round(2).to_dict("records"),
        "time_patterns": {
            "total_calendar_days": time_stats["total_calendar_days"],
            "active_trading_days": time_stats["active_trading_days"],
            "inactive_days": time_stats["inactive_days"],
            "non_saturday_inactive_dates": time_stats["non_saturday_inactive_dates"],
            "peak_day": time_stats["peak_day"],
            "peak_day_revenue": time_stats["peak_day_revenue"],
            "weekday": time_stats["weekday"].reset_index().round(2).to_dict("records"),
        },
        "charts_generated": charts,
    }
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run advanced retail EDA and export charts.")
    parser.add_argument("--clean-path", type=Path, default=DEFAULT_CLEAN_PATH)
    parser.add_argument("--cancelled-path", type=Path, default=DEFAULT_CANCELLED_PATH)
    parser.add_argument("--charts-dir", type=Path, default=DEFAULT_CHARTS_DIR)
    parser.add_argument("--metrics-path", type=Path, default=DEFAULT_METRICS_PATH)
    args = parser.parse_args()

    summary = run_eda_pipeline(
        clean_path=args.clean_path,
        cancelled_path=args.cancelled_path,
        charts_dir=args.charts_dir,
        metrics_path=args.metrics_path,
    )
    print("EDA completed. Charts generated:", summary["charts_generated"])
    print("KPIs:", summary["kpis"])


if __name__ == "__main__":
    main()
