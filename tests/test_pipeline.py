"""Unit and integration tests for retail cleaning, validation, RFM, and Power BI data prep."""

from __future__ import annotations

import pandas as pd
import pytest

from scripts.data_cleaning import clean_retail_data
from scripts.data_validation import validate_cleaned_sales
from scripts.prepare_powerbi_data import (
    build_dim_country,
    build_dim_customer,
    build_dim_date,
    build_dim_product,
    build_fact_sales,
    validate_star_schema,
)
from scripts.rfm_segmentation import SEGMENT_PLAYBOOK, assign_rfm_segment, compute_rfm


def _sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            # Valid sales rows (including one exact duplicate and trailing spaces)
            {"Invoice": "500001", "StockCode": "22423", "Description": " REGENCY CAKESTAND 3 TIER ", "Quantity": 2, "InvoiceDate": "2010-10-01 10:00:00", "Price": 12.75, "Customer ID": 10001.0, "Country": "United Kingdom"},
            {"Invoice": "500001", "StockCode": "22423", "Description": " REGENCY CAKESTAND 3 TIER ", "Quantity": 2, "InvoiceDate": "2010-10-01 10:00:00", "Price": 12.75, "Customer ID": 10001.0, "Country": "United Kingdom"},
            {"Invoice": "500002", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": 5, "InvoiceDate": "2010-11-15 11:00:00", "Price": 2.95, "Customer ID": 10002.0, "Country": "EIRE"},
            # Guest checkout (missing Customer ID - should be retained and flagged)
            {"Invoice": "500003", "StockCode": "85123A", "Description": "WHITE HANGING HEART T-LIGHT HOLDER", "Quantity": 4, "InvoiceDate": "2010-11-20 12:00:00", "Price": 2.95, "Customer ID": None, "Country": "United Kingdom"},
            # Cancelled invoice (should be separated)
            {"Invoice": "C500004", "StockCode": "22423", "Description": "REGENCY CAKESTAND 3 TIER", "Quantity": -1, "InvoiceDate": "2010-10-02 09:00:00", "Price": 12.75, "Customer ID": 10001.0, "Country": "United Kingdom"},
            # Bad debt adjustment
            {"Invoice": "A506401", "StockCode": "B", "Description": "Adjust bad debt", "Quantity": 1, "InvoiceDate": "2010-05-01 10:00:00", "Price": -100.0, "Customer ID": None, "Country": "United Kingdom"},
            # Non-cancelled negative quantity write-off
            {"Invoice": "500005", "StockCode": "22423", "Description": "damaged", "Quantity": -10, "InvoiceDate": "2010-06-01 10:00:00", "Price": 0.0, "Customer ID": None, "Country": "United Kingdom"},
            # Zero price
            {"Invoice": "500006", "StockCode": "22423", "Description": "REGENCY CAKESTAND 3 TIER", "Quantity": 1, "InvoiceDate": "2010-06-02 10:00:00", "Price": 0.0, "Customer ID": 10001.0, "Country": "United Kingdom"},
            # Non-product test & fee entries
            {"Invoice": "500007", "StockCode": "TEST001", "Description": "This is a test product.", "Quantity": 1, "InvoiceDate": "2010-06-03 10:00:00", "Price": 10.0, "Customer ID": 10001.0, "Country": "United Kingdom"},
            {"Invoice": "500008", "StockCode": "M", "Description": "Manual", "Quantity": 1, "InvoiceDate": "2010-06-04 10:00:00", "Price": 500.0, "Customer ID": 10001.0, "Country": "United Kingdom"},
            {"Invoice": "500009", "StockCode": "POST", "Description": "POSTAGE", "Quantity": 1, "InvoiceDate": "2010-06-05 10:00:00", "Price": 15.0, "Customer ID": 10002.0, "Country": "EIRE"},
        ]
    )


def test_clean_retail_data_removes_anomalies_and_duplicates():
    df_raw = _sample_raw_df()
    df_clean, df_cancelled, audit_df, comparison = clean_retail_data(df_raw)

    # 3 unique valid merchandise rows remain (500001 deduplicated + 500002 + 500003 guest)
    assert len(df_clean) == 3
    assert len(df_cancelled) == 1
    assert df_clean["Description"].tolist()[0] == "REGENCY CAKESTAND 3 TIER"
    assert df_clean["IsIdentifiedCustomer"].sum() == 2
    assert (~df_clean["IsIdentifiedCustomer"]).sum() == 1
    assert comparison["new_revenue"] == pytest.approx(2 * 12.75 + 5 * 2.95 + 4 * 2.95)
    assert not audit_df.empty
    checks = validate_cleaned_sales(df_clean, strict=True)
    assert all(c["passed"] for c in checks)


def test_rfm_segment_coverage_all_125_combinations():
    valid_segments = set(SEGMENT_PLAYBOOK.keys())
    observed = set()
    for r in range(1, 6):
        for f in range(1, 6):
            for m in range(1, 6):
                seg = assign_rfm_segment(r, f, m)
                assert seg in valid_segments
                observed.add(seg)
    assert observed == valid_segments


def test_rfm_and_star_schema_end_to_end_synthetic():
    # Build 15 identified customers + 1 guest so pd.qcut(q=5) has enough distinct rows
    rows = []
    for i in range(1, 16):
        for order_idx in range(1, (i % 5) + 2):
            rows.append(
                {
                    "Invoice": f"60{i:02d}{order_idx}",
                    "StockCode": f"1000{i % 3}",
                    "Description": f"PRODUCT {i % 3}",
                    "Quantity": i,
                    "InvoiceDate": f"2010-{(i % 11) + 1:02d}-{(order_idx * 3):02d} 10:00:00",
                    "Price": 5.0 + (i % 4),
                    "Customer ID": float(12000 + i),
                    "Country": "United Kingdom" if i % 2 == 0 else "Germany",
                }
            )
    rows.append(
        {
            "Invoice": "609999",
            "StockCode": "10000",
            "Description": "PRODUCT 0",
            "Quantity": 2,
            "InvoiceDate": "2010-11-15 10:00:00",
            "Price": 5.0,
            "Customer ID": None,
            "Country": "France",
        }
    )
    df_clean, _, _, _ = clean_retail_data(pd.DataFrame(rows))
    rfm_df, seg_summary, ref_date = compute_rfm(df_clean)

    assert ref_date == df_clean["InvoiceDate"].max() + pd.Timedelta(days=1)
    assert len(rfm_df) == 15
    assert seg_summary["CustomerCount"].sum() == 15
    assert seg_summary["TotalRevenue"].sum() == pytest.approx(rfm_df["Monetary"].sum())

    dim_date = build_dim_date(df_clean)
    dim_product = build_dim_product(df_clean)
    dim_country = build_dim_country(df_clean)
    dim_customer = build_dim_customer(rfm_df)
    fact_sales = build_fact_sales(df_clean, dim_country)

    checks = validate_star_schema(fact_sales, dim_date, dim_product, dim_country, dim_customer, rfm_df)
    assert all(c["passed"] for c in checks)
    assert (-1 in set(dim_customer["CustomerKey"]))


def test_generated_processed_and_powerbi_outputs_match_invariants():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    clean_path = root / "data" / "processed" / "cleaned_retail_data.csv"
    rfm_path = root / "data" / "processed" / "rfm_customer_segments.csv"
    pbi_dir = root / "powerbi" / "data"

    if not clean_path.exists() or not rfm_path.exists():
        pytest.skip("Processed CSVs not generated yet")

    df_clean = pd.read_csv(clean_path, parse_dates=["InvoiceDate"])
    rfm_df = pd.read_csv(rfm_path)
    fact_sales = pd.read_csv(pbi_dir / "fact_sales.csv")
    dim_date = pd.read_csv(pbi_dir / "dim_date.csv")
    dim_product = pd.read_csv(pbi_dir / "dim_product.csv")
    dim_country = pd.read_csv(pbi_dir / "dim_country.csv")
    dim_customer = pd.read_csv(pbi_dir / "dim_customer.csv")

    assert len(fact_sales) == len(df_clean)
    assert fact_sales["TotalPrice"].sum() == pytest.approx(df_clean["TotalPrice"].sum(), rel=1e-6)
    assert fact_sales["Invoice"].nunique() == df_clean["Invoice"].nunique()
    assert len(rfm_df) == df_clean["Customer ID"].dropna().nunique()
    checks = validate_star_schema(fact_sales, dim_date, dim_product, dim_country, dim_customer, rfm_df)
    assert all(c["passed"] for c in checks)

