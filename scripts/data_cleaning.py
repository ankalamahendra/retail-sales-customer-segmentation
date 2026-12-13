"""Modular data cleaning, quality auditing, and old-vs-new reconciliation pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
from typing import Any

import pandas as pd

from scripts.data_validation import NON_PRODUCT_STOCKCODES, validate_cleaned_sales


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_PATH = PROJECT_ROOT / "data" / "raw" / "online_retail_II.xlsx"
DEFAULT_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DEFAULT_OUTPUTS_DIR = PROJECT_ROOT / "outputs"

TEST_STOCKCODES = frozenset({"TEST001", "TEST002"})
FEE_AND_POSTAGE_CODES = frozenset({"DOT", "POST", "C2", "AMAZONFEE", "BANK CHARGES"})
ADJUSTMENT_CODES = NON_PRODUCT_STOCKCODES - TEST_STOCKCODES - FEE_AND_POSTAGE_CODES


def load_raw_data(filepath: Path = DEFAULT_RAW_PATH, sheet_name: int | str = 0) -> pd.DataFrame:
    """Load the raw Online Retail II Excel dataset."""
    if not filepath.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at {filepath}. Download online_retail_II.xlsx from UCI "
            "and place it in data/raw/."
        )
    return pd.read_excel(filepath, sheet_name=sheet_name)


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize string trimming, numeric casting, date parsing, and Customer ID types."""
    out = df.copy()
    out["Invoice"] = out["Invoice"].astype(str).str.strip()
    out["StockCode"] = out["StockCode"].astype(str).str.strip().str.upper()
    out["Country"] = out["Country"].astype(str).str.strip()

    # Preserve NaNs while stripping leading/trailing spaces and collapsing extra whitespace
    desc_mask = out["Description"].notna()
    out.loc[desc_mask, "Description"] = (
        out.loc[desc_mask, "Description"]
        .astype(str)
        .str.strip()
        .apply(lambda val: re.sub(r"\s+", " ", val))
    )

    out["InvoiceDate"] = pd.to_datetime(out["InvoiceDate"], errors="coerce")
    out["Quantity"] = pd.to_numeric(out["Quantity"], errors="coerce")
    out["Price"] = pd.to_numeric(out["Price"], errors="coerce")
    out["Customer ID"] = pd.to_numeric(out["Customer ID"], errors="coerce").astype("Int64")
    return out


def run_legacy_cleaning(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Reproduce the original notebook cleaning rules for transparent comparison."""
    df_leg = df_raw.copy()
    df_leg["Invoice"] = df_leg["Invoice"].astype(str)
    df_leg = df_leg[~df_leg["Invoice"].str.startswith("C")].copy()
    df_leg = df_leg.dropna(subset=["Description"])
    df_leg = df_leg[df_leg["Price"] > 0]
    df_leg = df_leg[df_leg["Quantity"] > 0]
    df_leg["TotalPrice"] = df_leg["Quantity"] * df_leg["Price"]
    return df_leg


def canonicalize_descriptions(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Assign each StockCode its most frequent clean Description to prevent SKU fragmentation."""
    out = df.copy()
    counts = (
        out.groupby(["StockCode", "Description"], as_index=False)
        .size()
        .sort_values(["StockCode", "size", "Description"], ascending=[True, False, True])
    )
    canonical_map = counts.drop_duplicates("StockCode").set_index("StockCode")["Description"]
    multi_desc_skus = int((counts.groupby("StockCode")["Description"].nunique() > 1).sum())
    out["Description"] = out["StockCode"].map(canonical_map)
    return out, multi_desc_skus


def _record_step(
    audit_rows: list[dict[str, Any]],
    step_order: int,
    rule_name: str,
    action: str,
    affected_rows: int,
    remaining_rows: int,
    affected_revenue: float,
    reason: str,
    business_impact: str,
) -> None:
    audit_rows.append(
        {
            "step_order": step_order,
            "rule_name": rule_name,
            "action": action,
            "affected_rows": int(affected_rows),
            "remaining_rows": int(remaining_rows),
            "affected_revenue_gbp": round(float(affected_revenue), 2),
            "reason": reason,
            "business_impact": business_impact,
        }
    )


def clean_retail_data(
    df_raw: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Clean raw retail transactions step-by-step and emit a full data quality audit."""
    audit_rows: list[dict[str, Any]] = []
    df = standardize_columns(df_raw)
    df["LineValue"] = df["Quantity"].fillna(0) * df["Price"].fillna(0)

    _record_step(
        audit_rows,
        1,
        "Raw Dataset Loaded",
        "Baseline",
        len(df),
        len(df),
        df["LineValue"].sum(),
        "Loaded Sheet 0 ('Year 2009-2010') from online_retail_II.xlsx.",
        "Establishes baseline scope: Dec 1, 2009 to Dec 9, 2010.",
    )

    # 2. Invalid dates or non-numeric Quantity/Price
    invalid_core = df["InvoiceDate"].isna() | df["Quantity"].isna() | df["Price"].isna()
    n_invalid_core = int(invalid_core.sum())
    rev_invalid_core = float(df.loc[invalid_core, "LineValue"].sum())
    df = df[~invalid_core].copy()
    _record_step(
        audit_rows,
        2,
        "Invalid Dates or Numeric Fields",
        "Removed",
        n_invalid_core,
        len(df),
        rev_invalid_core,
        "Ensures valid InvoiceDate, Quantity, and Price types before numerical filtering.",
        "Prevents coercion errors and NaN propagation in time-series and revenue aggregations.",
    )

    # 3. Cancelled invoices (Invoice starting with 'C') — preserve separately for return analysis
    cancel_mask = df["Invoice"].str.startswith("C")
    df_cancellations = df[cancel_mask].copy()
    df_cancellations["TotalPrice"] = df_cancellations["Quantity"] * df_cancellations["Price"]
    rev_cancelled = float(df_cancellations["TotalPrice"].sum())
    df = df[~cancel_mask].copy()
    _record_step(
        audit_rows,
        3,
        "Cancelled Invoices (Prefix 'C')",
        "Separated to cancelled_orders.csv",
        len(df_cancellations),
        len(df),
        rev_cancelled,
        f"Invoices starting with 'C' ({df_cancellations['Invoice'].nunique():,} unique credit notes) represent order cancellations/returns rather than completed gross sales.",
        "Prevents gross sales and order counts from mixing outbound orders with credit notes; preserved separately for return-rate analysis.",
    )

    # 4. Bad debt accounting adjustments (Prefix 'A')
    bad_debt_mask = df["Invoice"].str.startswith("A")
    n_bad_debt = int(bad_debt_mask.sum())
    rev_bad_debt = float(df.loc[bad_debt_mask, "LineValue"].sum())
    df = df[~bad_debt_mask].copy()
    _record_step(
        audit_rows,
        4,
        "Bad Debt Adjustments (Prefix 'A')",
        "Removed",
        n_bad_debt,
        len(df),
        rev_bad_debt,
        "Invoices starting with 'A' (StockCode 'B') represent back-office bad-debt write-offs with negative prices.",
        "Keeps financial write-offs out of merchandise sales and unit-price metrics.",
    )

    # 5. Non-cancelled negative or zero quantities (warehouse stock write-offs/adjustments)
    neg_qty_mask = df["Quantity"] <= 0
    n_neg_qty = int(neg_qty_mask.sum())
    rev_neg_qty = float(df.loc[neg_qty_mask, "LineValue"].sum())
    n_neg_qty_null_desc = int(df.loc[neg_qty_mask, "Description"].isna().sum())
    df = df[~neg_qty_mask].copy()
    _record_step(
        audit_rows,
        5,
        "Non-Cancelled Negative/Zero Quantities",
        "Removed",
        n_neg_qty,
        len(df),
        rev_neg_qty,
        f"Non-cancelled rows with Quantity <= 0 ({n_neg_qty_null_desc:,} null Description; {n_neg_qty - n_neg_qty_null_desc:,} warehouse notes like 'damages', 'lost', 'wet', 'MIA', all at Price £0.00).",
        "Removes internal inventory shrinkage/adjustment logs that carry £0.00 revenue and distort unit volume.",
    )

    # 6. Zero or negative prices
    bad_price_mask = df["Price"] <= 0
    n_bad_price = int(bad_price_mask.sum())
    rev_bad_price = float(df.loc[bad_price_mask, "LineValue"].sum())
    df = df[~bad_price_mask].copy()
    _record_step(
        audit_rows,
        6,
        "Zero or Negative Prices",
        "Removed",
        n_bad_price,
        len(df),
        rev_bad_price,
        "Rows with Price <= 0 represent complimentary items, unpriced entries, or manual zero-value postings.",
        "Ensures positive unit economics and avoids zero-price distortion in average selling price.",
    )

    # 7. Missing product descriptions
    null_desc_mask = df["Description"].isna()
    n_null_desc = int(null_desc_mask.sum())
    rev_null_desc = float(df.loc[null_desc_mask, "LineValue"].sum())
    df = df[~null_desc_mask].copy()
    _record_step(
        audit_rows,
        7,
        "Missing Product Descriptions",
        "Removed",
        n_null_desc,
        len(df),
        rev_null_desc,
        "Drops any remaining positive-price sales lines lacking a product description.",
        "Guarantees every retained line item maps to an identifiable product label.",
    )

    # 8. Exact duplicate transactions (after trimming strings, before canonicalizing SKU descriptions)
    dup_subset = [
        "Invoice",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "Price",
        "Customer ID",
        "Country",
    ]
    dup_mask = df.duplicated(subset=dup_subset, keep="first")
    n_dups = int(dup_mask.sum())
    rev_dups = float(df.loc[dup_mask, "LineValue"].sum())
    df = df[~dup_mask].copy()
    _record_step(
        audit_rows,
        8,
        "Exact Duplicate Transactions",
        "Removed",
        n_dups,
        len(df),
        rev_dups,
        "Removes identical repeated rows (same Invoice, StockCode, Description, Quantity, Timestamp, Price, Customer ID, Country) missed by the original notebook.",
        f"Eliminates £{rev_dups:,.2f} of artificial revenue inflation from double-logged POS entries.",
    )

    # 9. Dummy test products
    test_mask = df["StockCode"].isin(TEST_STOCKCODES)
    n_test = int(test_mask.sum())
    rev_test = float(df.loc[test_mask, "LineValue"].sum())
    df = df[~test_mask].copy()
    _record_step(
        audit_rows,
        9,
        "Test Product SKUs (TEST001, TEST002)",
        "Removed",
        n_test,
        len(df),
        rev_test,
        "Removes internal QA/test transactions labeled 'This is a test product.'.",
        "Prevents non-commercial test records from entering sales and customer metrics.",
    )

    # 10. Non-merchandise fees, postage, carriage & manual adjustments
    fee_mask = df["StockCode"].isin(FEE_AND_POSTAGE_CODES)
    n_fee = int(fee_mask.sum())
    rev_fee = float(df.loc[fee_mask, "LineValue"].sum())
    df = df[~fee_mask].copy()
    _record_step(
        audit_rows,
        10,
        "Postage, Carriage & Fee Codes (POST, DOT, C2, AMAZONFEE, BANK CHARGES)",
        "Removed",
        n_fee,
        len(df),
        rev_fee,
        "Excludes shipping fees, marketplace commissions, and bank fees so product rankings reflect actual merchandise.",
        "Prevents DOTCOM POSTAGE and POSTAGE from appearing as 'Top 10 Products' and separates shipping/fees from merchandise revenue.",
    )

    adj_mask = df["StockCode"].isin(ADJUSTMENT_CODES)
    n_adj = int(adj_mask.sum())
    rev_adj = float(df.loc[adj_mask, "LineValue"].sum())
    df = df[~adj_mask].copy()
    _record_step(
        audit_rows,
        11,
        "Manual & Accounting Adjustments (M, m, ADJUST, ADJUST2, D, S)",
        "Removed",
        n_adj,
        len(df),
        rev_adj,
        "Excludes manual ledger postings ('Manual', 'Adjustment by john/Peter', 'Discount', 'SAMPLES').",
        "Removes £262K+ of 'Manual' entries that previously ranked #1 in Top Products and skewed revenue.",
    )

    # Canonicalize SKU descriptions and add analytical helper fields
    df, multi_desc_skus = canonicalize_descriptions(df)
    df["TotalPrice"] = (df["Quantity"] * df["Price"]).round(4)
    df["IsIdentifiedCustomer"] = df["Customer ID"].notna()
    df["InvoiceYearMonth"] = df["InvoiceDate"].dt.to_period("M").astype(str)
    df["DayOfWeek"] = df["InvoiceDate"].dt.day_name()
    df = df.drop(columns=["LineValue"])

    # Informational/retained audit observations
    missing_cust = int((~df["IsIdentifiedCustomer"]).sum())
    missing_cust_rev = float(df.loc[~df["IsIdentifiedCustomer"], "TotalPrice"].sum())
    _record_step(
        audit_rows,
        12,
        "Missing Customer IDs (Guest/Unidentified Orders)",
        "Retained & Flagged (Excluded from RFM)",
        missing_cust,
        len(df),
        missing_cust_rev,
        "Orders without Customer ID are valid retail sales but cannot be linked to individual customer profiles.",
        f"Preserves £{missing_cust_rev:,.2f} ({missing_cust_rev / df['TotalPrice'].sum():.1%}) of genuine revenue in Sales Overview while isolating identified customers for RFM.",
    )

    pads_rows = int((df["StockCode"] == "PADS").sum())
    pads_rev = float(df.loc[df["StockCode"] == "PADS", "TotalPrice"].sum())
    _record_step(
        audit_rows,
        13,
        "Micro-Price Add-On Item (PADS at £0.001)",
        "Retained & Documented",
        pads_rows,
        len(df),
        pads_rev,
        "14 rows of 'PADS TO MATCH ALL CUSHIONS' priced at £0.001 each.",
        "Negligible revenue impact (£0.014) but flagged as minimum-price boundary outlier.",
    )

    unspec_rows = int((df["Country"] == "Unspecified").sum())
    unspec_rev = float(df.loc[df["Country"] == "Unspecified", "TotalPrice"].sum())
    _record_step(
        audit_rows,
        14,
        "Unspecified Country Label",
        "Retained & Documented",
        unspec_rows,
        len(df),
        unspec_rev,
        "Transactions recorded with Country = 'Unspecified'.",
        f"Retained in totals (£{unspec_rev:,.2f}) and explicitly surfaced as a geographic data caveat.",
    )

    # Old vs New comparison metadata
    df_legacy = run_legacy_cleaning(df_raw)
    comparison = {
        "raw_rows": int(len(df_raw)),
        "legacy_rows": int(len(df_legacy)),
        "legacy_revenue": float(df_legacy["TotalPrice"].sum()),
        "legacy_orders": int(df_legacy["Invoice"].astype(str).nunique()),
        "legacy_customers": int(df_legacy["Customer ID"].nunique()),
        "new_rows": int(len(df)),
        "new_revenue": float(df["TotalPrice"].sum()),
        "new_orders": int(df["Invoice"].nunique()),
        "new_customers": int(df["Customer ID"].dropna().nunique()),
        "new_products": int(df["StockCode"].nunique()),
        "multi_desc_skus_standardized": multi_desc_skus,
        "cancelled_rows": int(len(df_cancellations)),
        "cancelled_orders": int(df_cancellations["Invoice"].nunique()),
        "cancelled_value": float(df_cancellations["TotalPrice"].sum()),
    }

    validate_cleaned_sales(df, strict=True)
    audit_df = pd.DataFrame(audit_rows)
    return df, df_cancellations, audit_df, comparison


def write_data_quality_summary(
    audit_df: pd.DataFrame,
    comparison: dict[str, Any],
    output_path: Path,
) -> None:
    """Write a markdown summary comparing legacy vs. upgraded cleaning results."""
    row_diff = comparison["new_rows"] - comparison["legacy_rows"]
    rev_diff = comparison["new_revenue"] - comparison["legacy_revenue"]
    order_diff = comparison["new_orders"] - comparison["legacy_orders"]
    cust_diff = comparison["new_customers"] - comparison["legacy_customers"]

    lines = [
        "# Data Quality & Cleaning Summary",
        "",
        "## 1. Old vs. New Cleaning Reconciliation",
        "",
        "To maintain analytical transparency, the upgraded cleaning pipeline was benchmarked directly against the original notebook logic (`notebooks/retail_analysis.ipynb`).",
        "",
        "| Metric | Legacy Notebook | Upgraded Pipeline | Difference |",
        "|---|---:|---:|---:|",
        f"| Clean Transaction Rows | {comparison['legacy_rows']:,} | {comparison['new_rows']:,} | {row_diff:+,} |",
        f"| Gross Merchandise Revenue (£) | £{comparison['legacy_revenue']:,.2f} | £{comparison['new_revenue']:,.2f} | £{rev_diff:+,.2f} |",
        f"| Unique Orders (Invoices) | {comparison['legacy_orders']:,} | {comparison['new_orders']:,} | {order_diff:+,} |",
        f"| Identified Customers | {comparison['legacy_customers']:,} | {comparison['new_customers']:,} | {cust_diff:+,} |",
        f"| Unique Merchandise SKUs | — | {comparison['new_products']:,} | — |",
        "",
        f"- **SKU Description Standardization:** {comparison['multi_desc_skus_standardized']:,} `StockCode`s with multiple spelling/spacing variants were mapped to their most frequent canonical `Description`.",
        f"- **Cancellations Preserved Separately:** {comparison['cancelled_rows']:,} cancelled line items ({comparison['cancelled_orders']:,} unique credit-note invoices, gross value £{comparison['cancelled_value']:,.2f}) were isolated in `data/processed/cancelled_orders.csv` for return-rate analysis.",
        "",
        "## 2. Step-by-Step Audit Log",
        "",
        "| Step | Rule | Action | Affected Rows | Remaining Rows | Revenue Impact (£) | Reason |",
        "|---:|---|---|---:|---:|---:|---|",
    ]
    for _, row in audit_df.iterrows():
        lines.append(
            f"| {row['step_order']} | {row['rule_name']} | {row['action']} | "
            f"{row['affected_rows']:,} | {row['remaining_rows']:,} | "
            f"£{row['affected_revenue_gbp']:,.2f} | {row['reason']} |"
        )

    lines.extend(
        [
            "",
            "## 3. Key Caveats & Operational Notes",
            "",
            "1. **Incomplete Final Month:** The raw dataset spans `2009-12-01` through `2010-12-09`. December 2010 contains only 9 days of data and must not be interpreted as a full-month demand drop.",
            "2. **Saturday Operations:** Only 1 unique Saturday date appears in the dataset, indicating the business typically did not process orders on Saturdays.",
            "3. **Unidentified Guest Orders:** Orders lacking `Customer ID` are retained in storewide sales analysis (`IsIdentifiedCustomer = False`) and excluded from customer-level RFM segmentation.",
            "4. **Non-Merchandise Exclusions:** Separating `Manual`, `DOTCOM POSTAGE`, `POSTAGE`, `AMAZONFEE`, `ADJUST`, and `TEST001/002` prevents £466K+ of non-product postings from distorting Top Product rankings.",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_cleaning_pipeline(
    raw_path: Path = DEFAULT_RAW_PATH,
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
    outputs_dir: Path = DEFAULT_OUTPUTS_DIR,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Execute end-to-end loading, cleaning, validation, and export."""
    df_raw = load_raw_data(raw_path, sheet_name=0)
    df_clean, df_cancelled, audit_df, comparison = clean_retail_data(df_raw)

    processed_dir.mkdir(parents=True, exist_ok=True)
    outputs_dir.mkdir(parents=True, exist_ok=True)

    df_clean.to_csv(processed_dir / "cleaned_retail_data.csv", index=False)
    df_cancelled.to_csv(processed_dir / "cancelled_orders.csv", index=False)
    audit_df.to_csv(outputs_dir / "data_quality_report.csv", index=False)
    write_data_quality_summary(audit_df, comparison, outputs_dir / "data_quality_summary.md")
    return df_clean, df_cancelled, audit_df, comparison


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean Online Retail II dataset and generate audit report.")
    parser.add_argument("--raw-path", type=Path, default=DEFAULT_RAW_PATH)
    parser.add_argument("--processed-dir", type=Path, default=DEFAULT_PROCESSED_DIR)
    parser.add_argument("--outputs-dir", type=Path, default=DEFAULT_OUTPUTS_DIR)
    args = parser.parse_args()

    df_clean, df_cancelled, _, comparison = run_cleaning_pipeline(
        raw_path=args.raw_path,
        processed_dir=args.processed_dir,
        outputs_dir=args.outputs_dir,
    )
    print(f"Cleaned rows: {len(df_clean):,} | Revenue: £{comparison['new_revenue']:,.2f}")
    print(f"Orders: {comparison['new_orders']:,} | Identified Customers: {comparison['new_customers']:,}")
    print(f"Cancelled rows saved: {len(df_cancelled):,}")


if __name__ == "__main__":
    main()
