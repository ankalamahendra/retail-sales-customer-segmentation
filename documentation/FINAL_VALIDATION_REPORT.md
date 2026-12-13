# Final Validation Report

**Validation Date:** 2026-12-10  
**Scope:** End-to-end verification of Python ETL, EDA, RFM segmentation, Star Schema exports, Jupyter notebook execution, documentation links, and pytest suite.

---

## 1. Completed Improvements

1. **Comprehensive Repository Audit (`documentation/PROJECT_AUDIT.md`):** Inspected raw Excel workbook (`online_retail_II.xlsx`), existing notebook, screenshots, and `.pbix` internal layout/diagram metadata; identified exact duplicate inflation (£34.1K), non-product SKU pollution (`Manual`, `DOTCOM POSTAGE`, `POSTAGE`, `TEST001/002`), Dec 2009 + Dec 2010 axis merging, and Power BI `(Blank)` customer key behavior.
2. **Modular Data Cleaning & Validation (`scripts/data_cleaning.py`, `scripts/data_validation.py`):**
   - Cleaned dataset: 502,476 rows, £9,805,717.60 gross revenue, 20,573 orders, 4,285 identified customers, 4,089 case-normalized SKUs.
   - Separated 10,206 cancelled lines (`C` invoices) into `data/processed/cancelled_orders.csv`.
   - Canonicalized 425 StockCodes with multi-variant descriptions.
   - Retained and flagged 102,908 guest line items (`£1,166,060.39`) so storewide sales remain complete while RFM isolates 4,285 identified customers.
   - Produced full step-by-step audit trail (`outputs/data_quality_report.csv`, `outputs/data_quality_summary.md`) with Old vs. New reconciliation.
3. **Advanced EDA (`scripts/eda.py`):** Computed monthly, quarterly, MoM, daily run-rate, product Pareto, SKU return rate, country, customer frequency, and calendar gap analytics; generated 8 charts in `outputs/eda_charts/`.
4. **10-Segment RFM Engine (`scripts/rfm_segmentation.py`):** Implemented reproducible quintile scoring (`Reference Date = 2010-12-10 20:01:00`) across all 125 `(R,F,M)` combinations into 10 segments, exporting `data/processed/rfm_customer_segments.csv` and `outputs/rfm_segment_summary.csv`.
5. **Power BI Star Schema & Documentation (`powerbi/`):** Generated and validated `fact_sales.csv` (502,476 rows), `dim_date.csv` (374 rows), `dim_product.csv` (4,089 rows), `dim_country.csv` (40 rows), `dim_customer.csv` (4,286 rows including `-1` Guest), and `rfm_segments.csv` (4,285 rows), along with `theme.json`, `DAX_MEASURES.md`, `DATA_MODEL_GUIDE.md`, `DASHBOARD_DESIGN_GUIDE.md`, and `POWER_BI_SETUP_GUIDE.md`.
6. **3-Page Power BI Dashboard & Previews (`dashboard/`):** Completed and verified **`dashboard/retail_sales_dashboard.pbix`** (3 pages: `Executive Sales Overview` with 16 visuals, `Customer Segmentation & Behavior` with 14 visuals + page-level `IsIdentifiedCustomer` filter, `Product & Geographical Performance` with 13 visuals) alongside `sales_overview.png`, `customer_segmentation.png`, and `product_geography.png`, while preserving legacy `Sales Revenue Data.pbix`.
7. **Executive Insights & Portfolio README (`documentation/BUSINESS_INSIGHTS.md`, `README.md`):** Documented verified metrics, caveats, chart interpretations, and portfolio setup instructions.

---

## 2. File Inventory

### New Files Created
- `scripts/__init__.py`, `scripts/data_cleaning.py`, `scripts/data_validation.py`, `scripts/eda.py`, `scripts/rfm_segmentation.py`, `scripts/prepare_powerbi_data.py`, `scripts/render_dashboard_previews.py`
- `outputs/data_quality_report.csv`, `outputs/data_quality_summary.md`, `outputs/eda_summary.json`, `outputs/rfm_segment_summary.csv`, `outputs/business_insights.md`
- `outputs/eda_charts/01_monthly_revenue_and_mom_growth.png` through `08_rfm_segments_overview.png`
- `powerbi/data/{fact_sales.csv, dim_date.csv, dim_product.csv, dim_country.csv, dim_customer.csv, rfm_segments.csv}`
- `powerbi/{theme.json, DAX_MEASURES.md, DATA_MODEL_GUIDE.md, DASHBOARD_DESIGN_GUIDE.md, POWER_BI_SETUP_GUIDE.md}`
- `dashboard/retail_sales_dashboard.pbix`, `dashboard/product_geography.png`
- `documentation/{PROJECT_AUDIT.md, BUSINESS_INSIGHTS.md, FINAL_VALIDATION_REPORT.md}`
- `tests/test_pipeline.py`, `pytest.ini`

### Modified Files
- `notebooks/retail_analysis.ipynb` (updated to local relative paths & modular pipeline, executed end-to-end)
- `dashboard/sales_overview.png`, `dashboard/customer_segmentation.png` (replaced legacy taskbar screenshots with clean 16:9 design previews)
- `requirements.txt`, `.gitignore`, `README.md`

### Preserved Untouched
- `data/raw/online_retail_II.xlsx` (gitignored raw source)
- `dashboard/Sales Revenue Data.pbix` (legacy binary PBIX preserved intact)

---

## 3. Validation Results

| Check | Command | Result | Verified Scope |
|---|---|---|---|
| Data Cleaning & Quality Audit | `python -m scripts.data_cleaning` | **Passed** | 502,476 clean rows, £9,805,717.60 revenue, 20,573 orders, 4,285 customers, 10,206 cancelled rows |
| Advanced EDA & Charts | `python -m scripts.eda` | **Passed** | 7 EDA charts + `eda_summary.json` generated and visually inspected |
| RFM Segmentation | `python -m scripts.rfm_segmentation` | **Passed** | 4,285 customers across 10 segments + chart `08_rfm_segments_overview.png` |
| Star Schema Build & Keys | `python -m scripts.prepare_powerbi_data` | **Passed** | 10/10 key uniqueness and referential integrity checks passed |
| Dashboard Previews | `python -m scripts.render_dashboard_previews` | **Passed** | All 3 PNG previews rendered and visually verified |
| Notebook Execution | `jupyter nbconvert --to notebook --execute --inplace notebooks/retail_analysis.ipynb` | **Passed** | Executed cleanly end-to-end (exit code 0) |
| Automated Test Suite | `pytest -v` | **Passed (4/4)** | Synthetic cleaning, 125-cell RFM coverage, star-schema integrity, and actual CSV invariants |
| Power BI `.pbix` Structure | Python PBIR archive inspection | **Passed** | 3 pages verified in `dashboard/retail_sales_dashboard.pbix` (16 + 14 + 13 = 43 visuals; Star Schema & filters intact) |
| README Link Check | Python regex path check | **Passed (13/13)** | Zero broken local markdown or image links |

---

## 4. Optional Maintenance Notes

- `dashboard/retail_sales_dashboard.pbix` is complete and saved in `dashboard/`. When convenient, you can optionally replace `dashboard/sales_overview.png`, `customer_segmentation.png`, and `product_geography.png` with exported screenshots of your live Power BI Desktop pages, or keep the current high-resolution 16:9 blueprint renders.
- `powerbi/data/fact_sales.csv` is ~34.7 MB (under GitHub's 50 MB warning and 100 MB limit). If you prefer keeping the Git repository lightweight (like `data/processed/`), add `powerbi/data/fact_sales.csv` to `.gitignore` and regenerate it locally with `python -m scripts.prepare_powerbi_data`.

---

## 5. Known Limitations

- **Partial Final Month:** Data ends `2010-12-09 20:01:00` (Dec 2010 has 8 active trading days).
- **Single-Year Sheet Scope:** Follows Sheet 0 (`Year 2009-2010`); Sheet 1 (`Year 2010-2011`) remains available in `online_retail_II.xlsx` for multi-year extension.
- **No Cost/Profit Data:** Revenue figures represent gross merchandise revenue; COGS and profit margins are absent.
- **Guest Orders:** 102,908 line items (£1,166,060.39) lack `Customer ID` and are excluded from RFM scoring.
