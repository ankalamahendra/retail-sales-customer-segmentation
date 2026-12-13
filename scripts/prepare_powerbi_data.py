"""Prepare normalized Power BI star-schema CSV tables and validate all keys."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from scripts.data_validation import check_referential_integrity, check_unique_key


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CLEAN_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_retail_data.csv"
DEFAULT_RFM_PATH = PROJECT_ROOT / "data" / "processed" / "rfm_customer_segments.csv"
DEFAULT_PBI_DATA_DIR = PROJECT_ROOT / "powerbi" / "data"


def build_dim_date(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Create a contiguous calendar DimDate table covering the full transaction span."""
    min_date = df_clean["InvoiceDate"].dt.date.min()
    max_date = df_clean["InvoiceDate"].dt.date.max()
    dates = pd.date_range(min_date, max_date, freq="D")

    dim_date = pd.DataFrame({"Date": dates})
    dim_date["DateKey"] = dim_date["Date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["Year"] = dim_date["Date"].dt.year
    dim_date["QuarterNumber"] = dim_date["Date"].dt.quarter
    dim_date["Quarter"] = dim_date["Year"].astype(str) + " Q" + dim_date["QuarterNumber"].astype(str)
    dim_date["MonthNumber"] = dim_date["Date"].dt.month
    dim_date["MonthName"] = dim_date["Date"].dt.month_name()
    dim_date["MonthShort"] = dim_date["Date"].dt.strftime("%b")
    dim_date["YearMonth"] = dim_date["Date"].dt.strftime("%Y-%m")
    dim_date["YearMonthSort"] = dim_date["Date"].dt.strftime("%Y%m").astype(int)
    dim_date["MonthYearLabel"] = dim_date["Date"].dt.strftime("%b %Y")
    dim_date["DayOfMonth"] = dim_date["Date"].dt.day
    dim_date["DayOfWeekNumber"] = dim_date["Date"].dt.dayofweek + 1  # 1=Mon .. 7=Sun
    dim_date["DayOfWeek"] = dim_date["Date"].dt.day_name()
    dim_date["IsWeekend"] = dim_date["DayOfWeekNumber"].isin([6, 7])
    dim_date["IsPartialMonth"] = dim_date["YearMonth"] == "2010-12"
    dim_date["Date"] = dim_date["Date"].dt.strftime("%Y-%m-%d")

    cols = [
        "DateKey",
        "Date",
        "Year",
        "QuarterNumber",
        "Quarter",
        "MonthNumber",
        "MonthName",
        "MonthShort",
        "YearMonth",
        "YearMonthSort",
        "MonthYearLabel",
        "DayOfMonth",
        "DayOfWeekNumber",
        "DayOfWeek",
        "IsWeekend",
        "IsPartialMonth",
    ]
    return dim_date[cols]


def build_dim_product(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Create DimProduct with guaranteed unique StockCode primary key."""
    dim_product = (
        df_clean.groupby("StockCode", as_index=False)
        .agg(
            Description=("Description", "first"),
            AvgUnitPrice=("Price", "mean"),
            TotalOrders=("Invoice", "nunique"),
            TotalUnitsSold=("Quantity", "sum"),
            TotalRevenue=("TotalPrice", "sum"),
        )
        .sort_values("StockCode")
        .reset_index(drop=True)
    )
    dim_product["AvgUnitPrice"] = dim_product["AvgUnitPrice"].round(2)
    dim_product["TotalRevenue"] = dim_product["TotalRevenue"].round(2)
    return dim_product


def build_dim_country(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Create DimCountry with integer CountryKey and regional grouping."""
    countries = sorted(df_clean["Country"].unique())
    dim_country = pd.DataFrame({"Country": countries})
    dim_country["CountryKey"] = range(1, len(dim_country) + 1)
    dim_country["RegionGroup"] = dim_country["Country"].apply(
        lambda c: "United Kingdom" if c == "United Kingdom" else ("Unspecified" if c == "Unspecified" else "International")
    )
    dim_country["IsSpecified"] = dim_country["Country"] != "Unspecified"
    return dim_country[["CountryKey", "Country", "RegionGroup", "IsSpecified"]]


def build_dim_customer(rfm_df: pd.DataFrame) -> pd.DataFrame:
    """Create DimCustomer including an explicit Guest (-1) row for referential integrity."""
    identified = rfm_df[
        [
            "Customer ID",
            "Country",
            "Recency",
            "Frequency",
            "Monetary",
            "R_Score",
            "F_Score",
            "M_Score",
            "RFM_Score",
            "RFM_Total_Score",
            "Segment",
        ]
    ].copy()
    identified = identified.rename(columns={"Customer ID": "CustomerKey", "Country": "PrimaryCountry"})
    identified["CustomerKey"] = identified["CustomerKey"].astype(int)
    identified["CustomerIDLabel"] = identified["CustomerKey"].astype(str)
    identified["IsIdentifiedCustomer"] = True

    cols = [
        "CustomerKey",
        "CustomerIDLabel",
        "IsIdentifiedCustomer",
        "PrimaryCountry",
        "Segment",
        "RFM_Score",
        "RFM_Total_Score",
        "R_Score",
        "F_Score",
        "M_Score",
        "Recency",
        "Frequency",
        "Monetary",
    ]
    dim_customer = identified[cols].copy()
    for col in ["RFM_Total_Score", "R_Score", "F_Score", "M_Score", "Recency", "Frequency"]:
        dim_customer[col] = dim_customer[col].astype("Int64")
    guest_row = pd.DataFrame(
        {
            "CustomerKey": [-1],
            "CustomerIDLabel": ["Guest / Unidentified"],
            "IsIdentifiedCustomer": [False],
            "PrimaryCountry": ["Mixed / Unidentified"],
            "Segment": ["Guest / Unidentified"],
            "RFM_Score": ["Unidentified"],
            "RFM_Total_Score": pd.array([pd.NA], dtype="Int64"),
            "R_Score": pd.array([pd.NA], dtype="Int64"),
            "F_Score": pd.array([pd.NA], dtype="Int64"),
            "M_Score": pd.array([pd.NA], dtype="Int64"),
            "Recency": pd.array([pd.NA], dtype="Int64"),
            "Frequency": pd.array([pd.NA], dtype="Int64"),
            "Monetary": pd.array([pd.NA], dtype="Float64"),
        }
    )
    dim_customer["Monetary"] = dim_customer["Monetary"].astype("Float64")
    dim_customer = (
        pd.concat([guest_row, dim_customer], ignore_index=True)
        .sort_values("CustomerKey")
        .reset_index(drop=True)
    )
    return dim_customer


def build_fact_sales(df_clean: pd.DataFrame, dim_country: pd.DataFrame) -> pd.DataFrame:
    """Create normalized FactSales table keyed to DimDate, DimProduct, DimCustomer, DimCountry."""
    country_map = dim_country.set_index("Country")["CountryKey"]

    fact = pd.DataFrame(
        {
            "Invoice": df_clean["Invoice"].astype(str),
            "DateKey": df_clean["InvoiceDate"].dt.strftime("%Y%m%d").astype(int),
            "InvoiceDate": df_clean["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "StockCode": df_clean["StockCode"].astype(str),
            "CustomerKey": df_clean["Customer ID"].fillna(-1).astype(int),
            "CountryKey": df_clean["Country"].map(country_map).astype(int),
            "Quantity": df_clean["Quantity"].astype(int),
            "UnitPrice": df_clean["Price"].round(4),
            "TotalPrice": df_clean["TotalPrice"].round(4),
            "IsIdentifiedCustomer": df_clean["IsIdentifiedCustomer"].astype(bool),
        }
    )
    return fact


def validate_star_schema(
    fact_sales: pd.DataFrame,
    dim_date: pd.DataFrame,
    dim_product: pd.DataFrame,
    dim_country: pd.DataFrame,
    dim_customer: pd.DataFrame,
    rfm_segments: pd.DataFrame,
) -> list[dict]:
    """Verify key uniqueness and referential integrity across all Power BI tables."""
    checks = [
        check_unique_key(dim_date, "DateKey", "DimDate"),
        check_unique_key(dim_product, "StockCode", "DimProduct", case_insensitive=True),
        check_unique_key(dim_country, "CountryKey", "DimCountry"),
        check_unique_key(dim_country, "Country", "DimCountry", case_insensitive=True),
        check_unique_key(dim_customer, "CustomerKey", "DimCustomer"),
        check_unique_key(rfm_segments, "Customer ID", "RFMSegments"),
        check_referential_integrity(fact_sales, dim_date, "DateKey", "FactSales", "DimDate"),
        check_referential_integrity(fact_sales, dim_product, "StockCode", "FactSales", "DimProduct"),
        check_referential_integrity(fact_sales, dim_country, "CountryKey", "FactSales", "DimCountry"),
        check_referential_integrity(fact_sales, dim_customer, "CustomerKey", "FactSales", "DimCustomer"),
    ]
    failed = [c for c in checks if not c.passed]
    if failed:
        raise ValueError("Star schema validation failed: " + "; ".join(c.details for c in failed))
    return [asdict(c) for c in checks]


def run_prepare_powerbi(
    clean_path: Path = DEFAULT_CLEAN_PATH,
    rfm_path: Path = DEFAULT_RFM_PATH,
    output_dir: Path = DEFAULT_PBI_DATA_DIR,
) -> dict[str, int]:
    """Generate and validate all Power BI star-schema CSV files."""
    df_clean = pd.read_csv(clean_path, parse_dates=["InvoiceDate"])
    df_clean["Customer ID"] = pd.to_numeric(df_clean["Customer ID"], errors="coerce").astype("Int64")
    rfm_df = pd.read_csv(rfm_path)

    dim_date = build_dim_date(df_clean)
    dim_product = build_dim_product(df_clean)
    dim_country = build_dim_country(df_clean)
    dim_customer = build_dim_customer(rfm_df)
    fact_sales = build_fact_sales(df_clean, dim_country)

    validate_star_schema(fact_sales, dim_date, dim_product, dim_country, dim_customer, rfm_df)

    output_dir.mkdir(parents=True, exist_ok=True)
    fact_sales.to_csv(output_dir / "fact_sales.csv", index=False)
    dim_date.to_csv(output_dir / "dim_date.csv", index=False)
    dim_product.to_csv(output_dir / "dim_product.csv", index=False)
    dim_country.to_csv(output_dir / "dim_country.csv", index=False)
    dim_customer.to_csv(output_dir / "dim_customer.csv", index=False)
    rfm_df.to_csv(output_dir / "rfm_segments.csv", index=False)

    return {
        "fact_sales": len(fact_sales),
        "dim_date": len(dim_date),
        "dim_product": len(dim_product),
        "dim_country": len(dim_country),
        "dim_customer": len(dim_customer),
        "rfm_segments": len(rfm_df),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Power BI star-schema CSV datasets.")
    parser.add_argument("--clean-path", type=Path, default=DEFAULT_CLEAN_PATH)
    parser.add_argument("--rfm-path", type=Path, default=DEFAULT_RFM_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_PBI_DATA_DIR)
    args = parser.parse_args()

    counts = run_prepare_powerbi(
        clean_path=args.clean_path,
        rfm_path=args.rfm_path,
        output_dir=args.output_dir,
    )
    print("Power BI star-schema datasets created and validated:", counts)


if __name__ == "__main__":
    main()
