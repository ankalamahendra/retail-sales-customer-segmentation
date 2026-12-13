"""Reusable validation checks for cleaned retail data and Power BI star-schema tables."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Iterable, Sequence

import pandas as pd


NON_PRODUCT_STOCKCODES: frozenset[str] = frozenset(
    {
        "M",
        "m",
        "DOT",
        "POST",
        "C2",
        "AMAZONFEE",
        "ADJUST",
        "ADJUST2",
        "D",
        "BANK CHARGES",
        "S",
        "TEST001",
        "TEST002",
        "B",
        "CRUK",
    }
)


@dataclass
class ValidationCheck:
    """Represents the outcome of a single data validation assertion."""

    check_name: str
    passed: bool
    details: str


def check_required_columns(df: pd.DataFrame, required_columns: Sequence[str]) -> ValidationCheck:
    """Verify that all expected columns exist in the DataFrame."""
    missing = [col for col in required_columns if col not in df.columns]
    return ValidationCheck(
        check_name="required_columns",
        passed=len(missing) == 0,
        details="All required columns present." if not missing else f"Missing columns: {missing}",
    )


def check_no_nulls(df: pd.DataFrame, columns: Sequence[str]) -> ValidationCheck:
    """Verify that specified columns contain zero null values."""
    null_counts = {col: int(df[col].isna().sum()) for col in columns if df[col].isna().any()}
    return ValidationCheck(
        check_name=f"no_nulls[{','.join(columns)}]",
        passed=len(null_counts) == 0,
        details="Zero nulls found." if not null_counts else f"Null counts: {null_counts}",
    )


def check_positive_values(df: pd.DataFrame, columns: Sequence[str]) -> ValidationCheck:
    """Verify that numeric columns contain strictly positive (> 0) values."""
    violations = {}
    for col in columns:
        bad = int((df[col] <= 0).sum())
        if bad > 0:
            violations[col] = bad
    return ValidationCheck(
        check_name=f"strictly_positive[{','.join(columns)}]",
        passed=len(violations) == 0,
        details="All values > 0." if not violations else f"Non-positive counts: {violations}",
    )


def check_no_exact_duplicates(
    df: pd.DataFrame, subset: Sequence[str] | None = None
) -> ValidationCheck:
    """Verify that no exact duplicate rows remain."""
    dup_count = int(df.duplicated(subset=subset, keep="first").sum())
    return ValidationCheck(
        check_name="no_exact_duplicates",
        passed=dup_count == 0,
        details="Zero exact duplicates." if dup_count == 0 else f"Found {dup_count} duplicate rows.",
    )


def check_no_cancelled_or_adjustment_invoices(df: pd.DataFrame) -> ValidationCheck:
    """Verify no cancelled ('C') or bad-debt ('A') invoices remain in cleaned sales."""
    inv = df["Invoice"].astype(str).str.strip()
    bad_c = int(inv.str.startswith("C").sum())
    bad_a = int(inv.str.startswith("A").sum())
    total_bad = bad_c + bad_a
    return ValidationCheck(
        check_name="no_cancelled_or_bad_debt_invoices",
        passed=total_bad == 0,
        details="Zero C/A invoices." if total_bad == 0 else f"Found C={bad_c}, A={bad_a}.",
    )


def check_no_non_product_codes(
    df: pd.DataFrame, non_product_codes: Iterable[str] = NON_PRODUCT_STOCKCODES
) -> ValidationCheck:
    """Verify non-merchandise service, postage, adjustment, and test StockCodes are excluded."""
    codes = set(non_product_codes)
    found = df["StockCode"].astype(str).str.strip().isin(codes)
    count = int(found.sum())
    return ValidationCheck(
        check_name="no_non_product_stockcodes",
        passed=count == 0,
        details="Zero non-product StockCodes." if count == 0 else f"Found {count} non-product rows.",
    )


def check_unique_key(
    df: pd.DataFrame, key_column: str, table_name: str, case_insensitive: bool = False
) -> ValidationCheck:
    """Verify dimension table primary key uniqueness and non-nullability."""
    nulls = int(df[key_column].isna().sum())
    series = df[key_column]
    dups = int(series.duplicated().sum())
    ci_dups = int(series.astype(str).str.upper().duplicated().sum()) if case_insensitive else 0
    passed = nulls == 0 and dups == 0 and ci_dups == 0
    return ValidationCheck(
        check_name=f"unique_key[{table_name}.{key_column}]",
        passed=passed,
        details=(
            f"{table_name}.{key_column} is unique and non-null ({len(df):,} rows)."
            if passed
            else f"{table_name}.{key_column} failed: nulls={nulls}, duplicates={dups}, case_insensitive_dups={ci_dups}."
        ),
    )


def check_referential_integrity(
    fact_df: pd.DataFrame,
    dim_df: pd.DataFrame,
    key_column: str,
    fact_name: str = "Fact",
    dim_name: str = "Dim",
) -> ValidationCheck:
    """Verify all foreign keys in fact table exist in the corresponding dimension table."""
    fact_keys = set(fact_df[key_column].dropna().unique())
    dim_keys = set(dim_df[key_column].dropna().unique())
    missing = fact_keys - dim_keys
    return ValidationCheck(
        check_name=f"referential_integrity[{fact_name}->{dim_name}.{key_column}]",
        passed=len(missing) == 0,
        details=(
            f"All {len(fact_keys):,} keys matched."
            if not missing
            else f"{len(missing)} orphan keys in {fact_name}.{key_column}."
        ),
    )


def validate_cleaned_sales(df: pd.DataFrame, strict: bool = True) -> list[dict]:
    """Run the full validation suite on the cleaned retail sales dataset."""
    required = [
        "Invoice",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "Price",
        "Customer ID",
        "Country",
        "TotalPrice",
        "IsIdentifiedCustomer",
    ]
    checks = [
        check_required_columns(df, required),
        check_no_nulls(df, ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Country", "TotalPrice"]),
        check_positive_values(df, ["Quantity", "Price", "TotalPrice"]),
        check_no_exact_duplicates(
            df,
            subset=["Invoice", "StockCode", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"],
        ),
        check_no_cancelled_or_adjustment_invoices(df),
        check_no_non_product_codes(df),
    ]
    results = [asdict(c) for c in checks]
    failed = [c for c in checks if not c.passed]
    if strict and failed:
        msg = "; ".join(f"{c.check_name}: {c.details}" for c in failed)
        raise ValueError(f"Cleaned retail dataset validation failed -> {msg}")
    return results
