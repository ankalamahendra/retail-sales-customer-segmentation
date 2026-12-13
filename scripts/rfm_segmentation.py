"""Reproducible 10-segment RFM customer segmentation pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

from scripts.eda import PALETTE, configure_plot_style


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEAN_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_retail_data.csv"
DEFAULT_RFM_PATH = PROJECT_ROOT / "data" / "processed" / "rfm_customer_segments.csv"
DEFAULT_SUMMARY_PATH = PROJECT_ROOT / "outputs" / "rfm_segment_summary.csv"
DEFAULT_CHART_PATH = PROJECT_ROOT / "outputs" / "eda_charts" / "08_rfm_segments_overview.png"

SEGMENT_PLAYBOOK: dict[str, tuple[str, str]] = {
    "Champions": (
        "Most recent, frequent, and highest-spending customers (R>=4, F>=4, M>=4).",
        "Reward with VIP perks, early access to seasonal launches, and referral incentives.",
    ),
    "Loyal Customers": (
        "Consistent repeat buyers with strong spend and solid recency (R>=3, F>=3, M>=3).",
        "Upsell higher-margin bundles and enroll in tiered loyalty benefits.",
    ),
    "Cannot Lose Them": (
        "Historically elite frequent & high-spend buyers who have recently gone quiet (R<=2, F>=4, M>=4).",
        "Trigger urgent personal outreach, account review, and tailored win-back offers.",
    ),
    "Potential Loyalists": (
        "Recent repeat shoppers building momentum (R>=4, F>=2, not yet top M/F).",
        "Offer cross-category recommendations and second/third-order threshold perks.",
    ),
    "New Customers": (
        "Most recent first-quintile frequency buyers (R=5, F=1).",
        "Deliver onboarding welcome sequence and curated bestsellers to drive second purchase.",
    ),
    "Promising Customers": (
        "Recent low-frequency shoppers who have not returned yet (R=4, F=1).",
        "Send time-bound second-purchase nudge and seasonal product reminders.",
    ),
    "Customers Needing Attention": (
        "Mid-recency customers showing early signs of cooling off (R=3, outside Loyal).",
        "Re-engage with personalized product alerts and limited-time reactivation offers.",
    ),
    "At Risk": (
        "Lapsed customers with meaningful prior frequency or spend (R<=2, F>=3 or M>=3, excluding Cannot Lose Them).",
        "Test segmented win-back email flows highlighting popular items from past categories.",
    ),
    "Hibernating": (
        "Low-recency, low-frequency, low-spend buyers drifting toward churn (R=2, F<=2, M<=2).",
        "Include in low-cost seasonal clearance or holiday catalog campaigns.",
    ),
    "Lost Customers": (
        "Longest-inactive, lowest-frequency, lowest-spend cohort (R=1, F<=2, M<=2).",
        "Suppress high-cost outreach; test automated low-cost reactivation or sunset.",
    ),
}


def assign_rfm_segment(r: int, f: int, m: int) -> str:
    """Map integer R, F, M quintile scores (1-5) into 10 mutually exclusive segments."""
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r <= 2 and f >= 4 and m >= 4:
        return "Cannot Lose Them"
    if r >= 3 and f >= 3 and m >= 3:
        return "Loyal Customers"
    if r >= 4 and f >= 2:
        return "Potential Loyalists"
    if r == 5 and f == 1:
        return "New Customers"
    if r == 4 and f == 1:
        return "Promising Customers"
    if r == 3:
        return "Customers Needing Attention"
    if r <= 2 and (f >= 3 or m >= 3):
        return "At Risk"
    if r == 2:
        return "Hibernating"
    return "Lost Customers"


def compute_rfm(df_clean: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Calculate RFM metrics, quintile scores, 10 segments, and segment-level summary."""
    df_rfm = df_clean[df_clean["Customer ID"].notna()].copy()
    df_rfm["Customer ID"] = df_rfm["Customer ID"].astype(int)

    # Reproducible reference date derived from dataset max timestamp + 1 day
    reference_date = df_clean["InvoiceDate"].max() + pd.Timedelta(days=1)

    # Primary country per customer (by revenue, then frequency)
    cust_country = (
        df_rfm.groupby(["Customer ID", "Country"], as_index=False)["TotalPrice"]
        .sum()
        .sort_values(["Customer ID", "TotalPrice", "Country"], ascending=[True, False, True])
        .drop_duplicates("Customer ID")
        .set_index("Customer ID")["Country"]
    )

    rfm = df_rfm.groupby("Customer ID").agg(
        Recency=("InvoiceDate", lambda s: int((reference_date - s.max()).days)),
        Frequency=("Invoice", "nunique"),
        Monetary=("TotalPrice", "sum"),
        TotalQuantity=("Quantity", "sum"),
        FirstPurchaseDate=("InvoiceDate", "min"),
        LastPurchaseDate=("InvoiceDate", "max"),
    )
    rfm["Monetary"] = rfm["Monetary"].round(2)
    rfm["Country"] = rfm.index.map(cust_country)

    # Quintile scores (1-5); lower recency = higher score
    rfm["R_Score"] = pd.qcut(rfm["Recency"], q=5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F_Score"] = pd.qcut(rfm["Frequency"].rank(method="first"), q=5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M_Score"] = pd.qcut(rfm["Monetary"], q=5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["RFM_Score"] = (
        rfm["R_Score"].astype(str) + rfm["F_Score"].astype(str) + rfm["M_Score"].astype(str)
    )
    rfm["RFM_Total_Score"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]
    rfm["Segment"] = [
        assign_rfm_segment(int(r), int(f), int(m))
        for r, f, m in zip(rfm["R_Score"], rfm["F_Score"], rfm["M_Score"])
    ]

    rfm_out = rfm.reset_index().sort_values(["Monetary", "Frequency"], ascending=[False, False])

    total_customers = len(rfm_out)
    total_revenue = float(rfm_out["Monetary"].sum())

    seg_summary = (
        rfm_out.groupby("Segment", as_index=False)
        .agg(
            CustomerCount=("Customer ID", "count"),
            TotalRevenue=("Monetary", "sum"),
            AvgMonetary=("Monetary", "mean"),
            MedianMonetary=("Monetary", "median"),
            AvgRecencyDays=("Recency", "mean"),
            AvgFrequency=("Frequency", "mean"),
        )
        .sort_values("TotalRevenue", ascending=False)
        .reset_index(drop=True)
    )
    seg_summary["CustomerPct"] = (seg_summary["CustomerCount"] / total_customers * 100.0).round(2)
    seg_summary["RevenuePct"] = (seg_summary["TotalRevenue"] / total_revenue * 100.0).round(2)
    seg_summary["TotalRevenue"] = seg_summary["TotalRevenue"].round(2)
    seg_summary["AvgMonetary"] = seg_summary["AvgMonetary"].round(2)
    seg_summary["MedianMonetary"] = seg_summary["MedianMonetary"].round(2)
    seg_summary["AvgRecencyDays"] = seg_summary["AvgRecencyDays"].round(1)
    seg_summary["AvgFrequency"] = seg_summary["AvgFrequency"].round(2)
    seg_summary["BusinessInterpretation"] = seg_summary["Segment"].map(
        lambda s: SEGMENT_PLAYBOOK[s][0]
    )
    seg_summary["RecommendedAction"] = seg_summary["Segment"].map(
        lambda s: SEGMENT_PLAYBOOK[s][1]
    )
    return rfm_out, seg_summary, reference_date


def plot_rfm_overview(rfm: pd.DataFrame, seg_summary: pd.DataFrame, chart_path: Path) -> None:
    """Create a 2-panel RFM overview chart (Segment Share + Recency vs. Frequency)."""
    configure_plot_style()
    chart_path.parent.mkdir(parents=True, exist_ok=True)

    ordered = seg_summary.sort_values("TotalRevenue", ascending=True)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"width_ratios": [1.15, 1]})

    y = range(len(ordered))
    h = 0.38
    ax1.barh([i + h / 2 for i in y], ordered["RevenuePct"], height=h, color=PALETTE["navy"], label="% of Customer Revenue")
    ax1.barh([i - h / 2 for i in y], ordered["CustomerPct"], height=h, color=PALETTE["teal"], label="% of Customers")
    ax1.set_yticks(list(y))
    ax1.set_yticklabels(ordered["Segment"])
    for i, (_, row) in enumerate(ordered.iterrows()):
        ax1.text(row["RevenuePct"] + 0.5, i + h / 2, f"{row['RevenuePct']:.1f}% (£{row['TotalRevenue']/1e6:.2f}M)" if row["TotalRevenue"] >= 1e6 else f"{row['RevenuePct']:.1f}% (£{row['TotalRevenue']/1e3:.0f}K)", va="center", fontsize=7.5)
        ax1.text(row["CustomerPct"] + 0.5, i - h / 2, f"{row['CustomerPct']:.1f}% ({int(row['CustomerCount']):,})", va="center", fontsize=7.5)
    ax1.set_xlim(0, max(ordered["RevenuePct"].max(), ordered["CustomerPct"].max()) * 1.32)
    ax1.set_title("RFM Segments: Customer Share vs. Revenue Contribution")
    ax1.set_xlabel("Share (%)")
    ax1.legend(loc="lower right", frameon=True)

    seg_colors = {
        "Champions": "#0F2942",
        "Loyal Customers": "#0D9488",
        "Cannot Lose Them": "#DC2626",
        "At Risk": "#D97706",
        "Potential Loyalists": "#2563EB",
        "Customers Needing Attention": "#7C3AED",
        "New Customers": "#0EA5E9",
        "Promising Customers": "#10B981",
        "Hibernating": "#94A3B8",
        "Lost Customers": "#475569",
    }
    for seg_name, grp in rfm.groupby("Segment"):
        ax2.scatter(
            grp["Recency"],
            grp["Frequency"],
            s=18,
            alpha=0.6,
            color=seg_colors.get(seg_name, "#64748B"),
            label=seg_name,
        )
    ax2.set_yscale("log")
    ax2.set_title("Customer Recency vs. Purchase Frequency (Log Frequency)")
    ax2.set_xlabel("Recency (Days Since Last Purchase)")
    ax2.set_ylabel("Purchase Frequency (Unique Orders, Log Scale)")
    ax2.legend(loc="upper right", fontsize=7.5, ncol=2, frameon=True)

    plt.tight_layout()
    fig.savefig(chart_path, dpi=180)
    plt.close(fig)


def run_rfm_pipeline(
    clean_path: Path = DEFAULT_CLEAN_PATH,
    rfm_path: Path = DEFAULT_RFM_PATH,
    summary_path: Path = DEFAULT_SUMMARY_PATH,
    chart_path: Path = DEFAULT_CHART_PATH,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Load cleaned data, compute 10-segment RFM, export CSVs and summary chart."""
    df_clean = pd.read_csv(clean_path, parse_dates=["InvoiceDate"])
    df_clean["Customer ID"] = pd.to_numeric(df_clean["Customer ID"], errors="coerce").astype("Int64")

    rfm_df, seg_summary, ref_date = compute_rfm(df_clean)

    rfm_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    rfm_df.to_csv(rfm_path, index=False)
    seg_summary.to_csv(summary_path, index=False)
    plot_rfm_overview(rfm_df, seg_summary, chart_path)
    return rfm_df, seg_summary, ref_date


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 10-segment RFM customer segmentation.")
    parser.add_argument("--clean-path", type=Path, default=DEFAULT_CLEAN_PATH)
    parser.add_argument("--rfm-path", type=Path, default=DEFAULT_RFM_PATH)
    parser.add_argument("--summary-path", type=Path, default=DEFAULT_SUMMARY_PATH)
    parser.add_argument("--chart-path", type=Path, default=DEFAULT_CHART_PATH)
    args = parser.parse_args()

    rfm_df, seg_summary, ref_date = run_rfm_pipeline(
        clean_path=args.clean_path,
        rfm_path=args.rfm_path,
        summary_path=args.summary_path,
        chart_path=args.chart_path,
    )
    print(f"Reference Date: {ref_date} | Segmented Customers: {len(rfm_df):,}")
    print(seg_summary[["Segment", "CustomerCount", "CustomerPct", "TotalRevenue", "RevenuePct", "AvgMonetary", "AvgRecencyDays", "AvgFrequency"]].to_string(index=False))


if __name__ == "__main__":
    main()
