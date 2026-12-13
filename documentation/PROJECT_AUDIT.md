# Project Audit Report: Retail Sales & Customer Segmentation Analytics

**Audit Date:** 2026-12-10  
**Repository:** [ankalamahendra/retail-sales-customer-segmentation](https://github.com/ankalamahendra/retail-sales-customer-segmentation)  
**Dataset Audited:** `data/raw/online_retail_II.xlsx` (Sheet 0: `Year 2009-2010`, 525,461 rows; Dec 1, 2009 – Dec 9, 2010)

---

## 1. Existing Project Architecture

The existing repository follows a lightweight notebook-to-Power BI workflow:

```text
retail-sales-customer-segmentation/
├── data/
│   ├── raw/README.md               # Points to UCI Online Retail II (45MB Excel, gitignored)
│   └── processed/README.md         # Points to Google Drive outputs (gitignored CSVs)
├── notebooks/
│   └── retail_analysis.ipynb       # Single Colab notebook: load, clean, basic EDA, RFM, export
├── dashboard/
│   ├── Sales Revenue Data.pbix     # Power BI Desktop report (3.83 MB)
│   ├── sales_overview.png          # Full-window screenshot of Page 1
│   └── customer_segmentation.png   # Full-window screenshot of Page 2
├── requirements.txt                # pandas, matplotlib, openpyxl, jupyter
├── .gitignore
├── LICENSE
└── README.md
```

### Key Structural Observations
- **Notebook-only pipeline:** All Python logic resides in `notebooks/retail_analysis.ipynb` with hardcoded Google Colab paths (`/content/drive/MyDrive/...`), making local reproducibility fail without manual edits.
- **PBIX filename mismatch:** `README.md` references `dashboard/retail_sales_dashboard.pbix`, whereas the actual file in `dashboard/` is named `Sales Revenue Data.pbix`.
- **No modular scripts or automated tests:** No `scripts/`, `outputs/`, `powerbi/` modeling docs, or `tests/` directory exist.

---

## 2. Existing Features

1. **Data Ingestion & Basic Cleaning (`notebooks/retail_analysis.ipynb`):**
   - Loads Sheet 0 (`Year 2009-2010`, 525,461 rows × 8 columns) from `online_retail_II.xlsx`.
   - Filters out cancelled invoices (`Invoice` starting with `'C'`, 10,206 rows).
   - Drops rows with missing `Description`.
   - Keeps rows with `Price > 0` and `Quantity > 0`.
   - Computes `TotalPrice = Quantity * Price` and exports `cleaned_retail_data.csv` (511,565 rows).
2. **Basic Exploratory Data Analysis:**
   - Monthly revenue line plot (`2009-12` through `2010-12`).
   - Top 10 products by revenue (printed table).
   - Top 10 countries by revenue (printed table).
   - Revenue by day of week (printed table) + Saturday investigation discovering only 1 unique Saturday date (400 rows) in the dataset.
3. **RFM Customer Segmentation:**
   - Filters to rows with non-null `Customer ID` (407,664 rows; 4,312 unique customers).
   - Uses reproducible reference date `max(InvoiceDate) + 1 day` (`2010-12-10 20:01:00`).
   - Computes Recency, Frequency (`Invoice.nunique()`), and Monetary (`TotalPrice.sum()`).
   - Quintile scoring (`1–5`) via `pd.qcut` (with `rank(method='first')` for Frequency).
   - Maps customers into 7 segments: `Champions`, `Loyal Customers`, `New Customers`, `At Risk`, `Lost`, `Promising`, `Needs Attention`, and exports `rfm_segments.csv`.
4. **Power BI Dashboard (`dashboard/Sales Revenue Data.pbix`):**
   - Two pages: `Sales Overview` (1500×900) and `Customer Segmentation` (1280×720).
   - Displays 4 KPI cards, 4 charts on Page 1, and 4 visuals (donut, bar, scatter, table) on Page 2.

---

## 3. Data Quality Issues Identified in Existing Implementation

Auditing the raw dataset (`525,461` rows) against the existing cleaning output (`511,565` rows, **£10,305,892.02** revenue) revealed several material issues that were missed or left undocumented:

| Issue Category | Raw Count | Impact on Existing Cleaned Output (`511,565` rows) | Severity |
|---|---|---|---|
| **Exact Duplicate Transactions** | 6,865 duplicate rows (13,283 rows involved) | **6,835 duplicate rows retained**, inflating total revenue by **£34,129.36** | High |
| **Non-Product / Service / Fee / Test StockCodes** | `M`, `m`, `DOT`, `POST`, `AMAZONFEE`, `ADJUST`, `ADJUST2`, `C2`, `D`, `BANK CHARGES`, `S`, `TEST001`, `TEST002` | **2,259 rows retained**, inflating revenue by **£466,161.21** and polluting Top 10 Products (`Manual` ranked #1 at £262.6K, `DOTCOM POSTAGE` #4, `POSTAGE` #9) | Critical |
| **Test Product Records** | `TEST001` (9 rows), `TEST002` (1 row) | **£226.00** of dummy test transactions included in sales and RFM | High |
| **Description Whitespace & Inconsistency** | 97,854 rows with leading/trailing whitespace; 449 StockCodes with >1 Description | Splits identical products across multiple labels and breaks clean `DimProduct` primary keys | Medium |
| **Missing Customer IDs** | 107,927 raw rows | **103,901 rows** in cleaned data lack `Customer ID` (20.31% of rows), excluded from RFM without quantification of revenue share | Medium |
| **Non-Cancelled Negative Quantities** | 2,121 rows (`Invoice` not starting with `C`) | Dropped silently without documenting that all 2,121 have `Price == 0` (warehouse write-offs: `"damages"`, `"lost"`, `"wet"`, `"smashed"`, `"MIA"`) | Low-Med |
| **Bad Debt Adjustments (`A` Invoices)** | 3 rows (`A506401`, `A516228`, `A528059`, `StockCode='B'`, `Price < 0`) | Dropped silently without classification | Low |
| **Cancelled Orders (`C` Invoices)** | 10,206 rows across 4,592 invoices (including 1 edge case `C496350` with `Quantity=1`) | Dropped entirely with no return/cancellation rate analysis | Medium |
| **Zero-Price Records** | 1,566 non-cancelled rows with `Quantity > 0, Price == 0` | Dropped without quantifying free samples/adjustments | Low |
| **Extreme Micro-Price Item (`PADS`)** | 14 rows at `Price = £0.001` | Nominal £0.001 cushion pad line items retained in `Price > 0` | Low |
| **Incomplete Final Month** | Dataset ends `2010-12-09 20:01:00` | December 2010 has only 9 days (£438,852.65 vs Nov £1,470,272.48) | High (Analytical) |
| **`Unspecified` Country** | 306 rows in cleaned data | Unmapped country label left unflagged | Low |

*Note:* The Excel workbook also contains a second sheet (`Year 2010-2011`), which is outside the original project's Dec 2009 – Dec 2010 scope. Preserving Sheet 0 as the core analysis scope allows direct before/after comparison while documenting Sheet 1 as a multi-year expansion path.

---

## 4. Existing Analytical Methods & Gaps

### EDA Gaps
- **Only 1 chart generated** in the notebook (monthly revenue line chart). Product, country, and weekday outputs were text-only `print()` statements.
- **Missing analyses:** No quarterly revenue, month-over-month (MoM) growth, product concentration / Pareto analysis, lowest-performing products, return/cancellation patterns by product or customer, repeat vs. one-time customer breakdown, purchase frequency distribution, or daily transaction gap analysis.

### RFM Segmentation Gaps
- **Segment definition gaps:** Only 7 segments exist; standard high-value segments such as **Potential Loyalists**, **Cannot Lose Them**, and **Hibernating** are missing or mislabeled:
  - Existing rule `r <= 2 and f >= 4 and m >= 4` is labeled **`At Risk`**, though in standard RFM frameworks low-recency + top-frequency + top-monetary customers represent **Cannot Lose Them** (highest-priority win-back), while broader declining repeat buyers (`r <= 2` and `f >= 3` or `m >= 3`) are **At Risk**.
  - `New Customers` (`r >= 4, f <= 2`) vs `Promising` (`r >= 3, f <= 2`) ignores `R=5, F=1` true newcomers vs `R=4–5, F=2–3` Potential Loyalists.
- **No segment-level behavioral diagnostics:** Missing average recency, average frequency, percentage of customers, percentage of revenue, and structured business recommendation table inside the pipeline.
- **Output filename inconsistency:** Notebook exports `rfm_segments.csv` whereas target structure uses `rfm_customer_segments.csv`.

---

## 5. Dashboard Limitations (`dashboard/Sales Revenue Data.pbix`)

Inspecting `Report/Layout`, `DiagramLayout`, and the PNG screenshots revealed specific technical and visual defects:

1. **Broken Time-Series Axis on Page 1:** The line chart uses `InvoiceDate.Variation.Date Hierarchy.Month`, which aggregates **December 2009 (£825.7K) and December 2010 (£438.9K) into a single "December" point (~£1.26M)**, distorting both seasonality and the incomplete-month caveat.
2. **Non-Product Pollution in Top 10 Products:** `Manual` (#1), `DOTCOM POSTAGE` (#4), and `POSTAGE` (#9) dominate the Top 10 Products chart.
3. **Disconnected Data Model:** `DiagramLayout` contains only two flat tables (`cleaned_retail_data` and `rfm_segments`) with no star schema (`DimDate`, `DimProduct`, `DimCustomer`, `DimCountry`), no dedicated DAX measures table (relying on implicit `Sum(...)`, `Count(...)` aggregations except one `Average Order Value` measure), and raw `Customer ID` blanks creating a `(Blank)` bucket (`4.313K` vs `4,312`).
4. **Inconsistent Page Sizes & Visual Polish:**
   - Page 1 (`Sales Overview`) is `1500×900` while Page 2 (`Customer Segmentation`) is `1280×720`.
   - Dark black background with stark white KPI cards and grey bars lacks visual hierarchy.
   - Redundant manual title shapes placed beneath default Power BI visual headers (`Sum of TotalPrice by Month` + `Monthly Revenue Trend`).
   - Indian locale number formatting (`3,49,164.35`) without `£` GBP currency symbol.
   - Zero interactive slicers (no Date, Country, Product, Segment, or RFM Score slicers).
   - Missing Page 3 (Product & Geographical Performance).
   - Screenshots show the full Power BI Desktop UI chrome and Windows taskbar instead of clean report views.

---

## 6. Missing Business Insights

- Revenue concentration / Pareto metrics at both the **product** (SKU) and **country** (UK vs. international) levels.
- Impact of **unidentified guest transactions** (`Customer ID` null) vs. identified B2B/wholesale vs. retail customers.
- **Repeat purchase rate** and order frequency distribution (one-time vs. multi-order buyers).
- **Cancellation & return rate** quantification (order count and gross value of `C` invoices).
- **Operational calendar anomalies** beyond Saturdays (e.g., bank holidays, December 2010 partial coverage, MoM volatility).

---

## 7. Recommended Improvements & Files to Create/Modify

### New Modular Pipeline & Documentation
- `scripts/data_cleaning.py` & `scripts/data_validation.py` — modular cleaning with explicit step-by-step audit logging, deduplication, whitespace normalization, and non-product/test StockCode separation + old-vs-new reconciliation.
- `scripts/eda.py` — comprehensive EDA across sales, products, geography, customer behavior, and time patterns, generating annotated charts in `outputs/eda_charts/`.
- `scripts/rfm_segmentation.py` — reproducible 10-segment RFM engine exporting `data/processed/rfm_customer_segments.csv` and segment KPIs.
- `scripts/prepare_powerbi_data.py` — builds clean star-schema CSVs in `powerbi/data/` (`fact_sales.csv`, `dim_date.csv`, `dim_product.csv`, `dim_customer.csv`, `dim_country.csv`, `rfm_segments.csv`).
- `outputs/data_quality_report.csv` & `outputs/data_quality_summary.md`.
- `powerbi/DAX_MEASURES.md`, `powerbi/DATA_MODEL_GUIDE.md`, `powerbi/DASHBOARD_DESIGN_GUIDE.md`, `powerbi/POWER_BI_SETUP_GUIDE.md`, `powerbi/theme.json`.
- `documentation/BUSINESS_INSIGHTS.md` & `documentation/FINAL_VALIDATION_REPORT.md`.
- `tests/` — pytest suite validating cleaning rules, validation assertions, RFM scoring/segmentation, and star-schema key uniqueness.

### Existing Files to Update (Preserving Valid Work)
- `notebooks/retail_analysis.ipynb` — update to run cleanly locally using relative paths and modular scripts, reproducing all upgraded outputs.
- `requirements.txt` & `.gitignore` — add `numpy`, `seaborn`, `scipy`, `pytest` (and keep large raw/processed data ignored safely).
- `dashboard/` — preserve `Sales Revenue Data.pbix` (documenting whether direct binary PBIX update is supported in environment), generate clean 3-page visual preview/reference renders (`sales_overview.png`, `customer_segmentation.png`, `product_geography.png`) if Power BI Desktop GUI automation is unavailable.
- `README.md` — full portfolio-grade rewrite aligned with verified metrics and deliverables.
