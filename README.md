# Retail Sales & Customer Segmentation Analytics

An end-to-end retail Business Intelligence and Customer Analytics solution built with **Python (Pandas, NumPy, Matplotlib, Seaborn, Pytest)** and **Power BI (Star Schema, DAX)** on the **UCI Online Retail II** dataset (`Year 2009-2010`, 525,461 raw transactions).

---

## 1. Project Overview

This solution transforms raw UK e-commerce/wholesale transaction logs into an executive-ready analytics pipeline:
- **Audited & Deduplicated Data Engineering:** Separates credit-note cancellations (`10,206` rows), removes exact duplicate POS rows (`6,835` rows, **£34,129.36** inflation), strips dummy test SKUs (`TEST001/002`), and isolates non-merchandise fees/adjustments (`Manual`, `DOTCOM POSTAGE`, `POSTAGE`, `AMAZONFEE`, `ADJUST`) so product analytics reflect true retail SKUs.
- **Comprehensive Exploratory Data Analysis (EDA):** Analyzes revenue growth, active-trading-day run-rates, SKU Pareto concentration, product return hotspots, regional/wholesale hubs, repeat customer behavior, and operational calendar gaps across 8 publication-ready charts.
- **10-Segment RFM Customer Engine:** Scores **4,285 identified customers** across Recency, Frequency, and Monetary quintiles using a reproducible dataset-derived reference date (`2010-12-10`) and maps every customer into 10 actionable lifecycle tiers.
- **Power BI Star Schema & 3-Page Dashboard Blueprint:** Exports normalized `FactSales` and 4 dimension tables (`DimDate`, `DimProduct`, `DimCountry`, `DimCustomer`) with documented DAX measures, a custom JSON theme, and a 3-page dashboard design.

---

## 2. Business Problem

A UK-based online giftware retailer (serving both retail shoppers and international B2B/wholesale accounts) needs clear answers to:
1. **Sales & Seasonality:** How does merchandise revenue evolve month-over-month, and how should partial-period or calendar anomalies (e.g., Dec 1–9 coverage, Saturday closures) be interpreted?
2. **Product & Return Drivers:** Which SKUs drive revenue versus unit volume, how concentrated is catalog revenue, and which products suffer high cancellation/return rates?
3. **Geography & Channels:** How dependent is the business on the UK, and which international markets act as wholesale hubs versus multi-customer retail markets?
4. **Customer Value & Churn Risk:** How concentrated is revenue among loyal buyers, and which high-value lapsed accounts require immediate retention campaigns?

---

## 3. Project Objectives

- Establish a reproducible, modular Python ETL and validation pipeline (`scripts/` + `tests/`).
- Quantify every data-cleaning rule with transparent before/after reconciliation (`outputs/data_quality_report.csv`).
- Uncover product, regional, temporal, and customer insights without conflating revenue with profit.
- Deliver a clean Star Schema data model, DAX measure library, theme, and 3-page Power BI design ready for executive reporting and technical interviews.

---

## 4. Dataset Description & Source

- **Source:** [Online Retail II Dataset — UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- **Scope Used:** Sheet 0 (`Year 2009-2010`), spanning **December 1, 2009 – December 9, 2010** (**525,461 raw rows**, 8 columns: `Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `Customer ID`, `Country`).
- **Local Setup:** Raw Excel file (`data/raw/online_retail_II.xlsx`) and large processed CSVs are gitignored; see [data/raw/README.md](data/raw/README.md) and section 13 below to regenerate all tables locally.

---

## 5. Tools & Technologies

| Layer | Technologies |
|---|---|
| **Data Engineering & Validation** | Python 3.12, Pandas, NumPy, OpenPyXL, Pytest |
| **EDA & Visualization** | Matplotlib, Seaborn, Jupyter Notebook |
| **Customer Segmentation** | Quintile RFM Scoring (`pd.qcut`), 10-Segment Lifecycle Engine |
| **Business Intelligence** | Power BI Desktop, Star Schema Modeling, DAX, Custom JSON Theme |

---

## 6. Project Architecture

```mermaid
flowchart LR
    A["Raw Excel<br/>online_retail_II.xlsx<br/>(525,461 rows)"] --> B["scripts/data_cleaning.py<br/>& data_validation.py"]
    B --> C["cleaned_retail_data.csv<br/>(502,476 rows | £9.81M)"]
    B --> D["cancelled_orders.csv<br/>(10,206 rows)"]
    B --> E["outputs/data_quality_report.csv<br/>& data_quality_summary.md"]
    C --> F["scripts/eda.py"]
    D --> F
    F --> G["outputs/eda_charts/<br/>(8 analytical charts)"]
    C --> H["scripts/rfm_segmentation.py"]
    H --> I["rfm_customer_segments.csv<br/>(4,285 customers, 10 segments)"]
    C --> J["scripts/prepare_powerbi_data.py"]
    I --> J
    J --> K["powerbi/data/<br/>FactSales + 4 Dimensions"]
    K --> L["Power BI 3-Page Dashboard<br/>DAX + theme.json"]
```

---

## 7. Data Cleaning Methodology (Old vs. New Reconciliation)

The upgraded cleaning pipeline (`scripts/data_cleaning.py`) preserves transparency by benchmarking directly against the legacy notebook rules:

| Metric | Legacy Notebook | Upgraded Pipeline | Difference |
|---|---:|---:|---:|
| Clean Transaction Rows | 511,565 | **502,476** | -9,089 |
| Gross Merchandise Revenue | £10,305,892.02 | **£9,805,717.60** | -£500,174.42 |
| Unique Orders (Invoices) | 20,951 | **20,573** | -378 |
| Identified Customers | 4,312 | **4,285** | -27 |
| Unique Merchandise SKUs | — | **4,089** | — |

### Key Cleaning Upgrades
1. **Deduplication:** Removed **6,835 exact duplicate rows** (**£34,129.36** revenue inflation).
2. **Non-Merchandise Isolation:** Excluded **1,645 postage/fee lines** (`DOT`, `POST`, `C2`, `AMAZONFEE`, `BANK CHARGES`; £193,128.53), **599 manual/accounting adjustments** (`M`, `m`, `ADJUST`, `ADJUST2`, `D`, `S`; £272,690.53), and **10 QA test rows** (`TEST001/002`; £226.00) so `Manual` and `POSTAGE` no longer pollute Top 10 Products.
3. **Returns Separated, Not Lost:** Preserved **10,206 cancelled lines** (4,592 credit-note invoices) in `data/processed/cancelled_orders.csv` for return-rate diagnostics.
4. **SKU Canonicalization:** Standardized **425 StockCodes** with spacing/spelling variants to their most frequent clean `Description`, guaranteeing unique keys in `DimProduct`.
5. **Guest Orders Retained & Flagged:** Kept **102,908 guest line items** (**£1,166,060.39**, 11.9% of revenue) in storewide totals (`CustomerKey = -1` in Power BI) while excluding them from RFM scoring.

Full audit log: [outputs/data_quality_report.csv](outputs/data_quality_report.csv) | [outputs/data_quality_summary.md](outputs/data_quality_summary.md).

---

## 8. Exploratory Data Analysis Methodology

`scripts/eda.py` evaluates five analytical pillars and generates 8 annotated charts in `outputs/eda_charts/`:
- **Sales Performance:** Monthly, quarterly, MoM growth, and revenue per active trading day.
- **Product Performance:** Top 10 by revenue and units, long-tail SKU count, Pareto curve, and SKU return rates.
- **Geographical Performance:** UK vs. international split, order share, customer density, and AOV by country.
- **Customer Behavior:** Identified vs. guest share, repeat vs. one-time buyers, frequency tiers, and spend skewness.
- **Time-Based Patterns:** Weekday run-rates, Saturday anomaly, UK bank holiday closures, and daily moving averages.

---

## 9. RFM Segmentation Methodology

`scripts/rfm_segmentation.py` evaluates **4,285 identified customers** using a reproducible snapshot date of **`2010-12-10 20:01:00`** (`max(InvoiceDate) + 1 day`):
- **Recency (R):** Days since last purchase (`pd.qcut` 5=most recent, 1=oldest).
- **Frequency (F):** Distinct completed invoices (`pd.qcut` on `rank(method='first')`, 5=most frequent).
- **Monetary (M):** Total cleaned merchandise spend (`pd.qcut`, 5=highest spend).

| Segment | Customers (%) | Revenue (£ / %) | Avg Spend | Avg Recency | Avg Orders | Strategic Focus |
|---|---:|---:|---:|---:|---:|---|
| **Champions** | 921 (21.5%) | £5,628,556 (65.2%) | £6,111 | 13.6d | 11.6 | VIP perks, early seasonal access, referrals |
| **Loyal Customers** | 753 (17.6%) | £1,196,887 (13.9%) | £1,589 | 37.1d | 4.2 | Tiered loyalty rewards & cross-sell bundles |
| **Cannot Lose Them** | 218 (5.1%) | £655,140 (7.6%) | £3,005 | 126.2d | 5.9 | Urgent personal outreach & tailored win-back |
| **At Risk** | 667 (15.6%) | £576,815 (6.7%) | £865 | 164.4d | 2.3 | Segmented win-back email tests |
| **Customers Needing Attention** | 401 (9.4%) | £170,678 (2.0%) | £426 | 53.3d | 1.4 | Restock alerts & limited-time nudges |
| **Potential Loyalists** | 365 (8.5%) | £165,463 (1.9%) | £453 | 19.1d | 1.9 | 2nd/3rd-order threshold incentives |
| **Lost Customers** | 545 (12.7%) | £120,861 (1.4%) | £222 | 270.2d | 1.1 | Low-cost automation or sunset |
| **Hibernating** | 276 (6.4%) | £62,556 (0.7%) | £227 | 115.9d | 1.1 | Seasonal catalog campaigns only |
| **Promising Customers** | 89 (2.1%) | £43,987 (0.5%) | £494 | 25.8d | 1.0 | Curated bestseller follow-ups |
| **New Customers** | 50 (1.2%) | £18,715 (0.2%) | £374 | 8.6d | 1.0 | Welcome sequence for 2nd purchase |

---

## 10. Power BI Dashboard (3-Page Star Schema Report)

Open **`dashboard/retail_sales_dashboard.pbix`** in Power BI Desktop to interact with all 3 pages (43 visuals backed by the Star Schema in `powerbi/data/`, `powerbi/theme.json`, and `_Measures` DAX library). The images below show the 16:9 layout previews; the original legacy file (`dashboard/Sales Revenue Data.pbix`) is preserved for audit comparison.

### Page 1: Executive Sales Overview
![Executive Sales Overview](dashboard/sales_overview.png)

### Page 2: Customer Segmentation & Retention Analytics
![Customer Segmentation](dashboard/customer_segmentation.png)

### Page 3: Product & Geographical Performance
![Product and Geographical Performance](dashboard/product_geography.png)

---

## 11. Key Business Insights

1. **Q4 Seasonal Peak & December Run-Rate:** Revenue peaked in **November 2010 (£1,429,751.84, +30.6% MoM)**. Although December 2010 shows **£408,004.93**, it covers **only 8 active trading days (Dec 1–9)**; its daily run-rate was **£51,000.62/day** (second highest of the year behind November's **£54,990.46/day**).
2. **Hero Merchandise & Return Hotspots:** `REGENCY CAKESTAND 3 TIER` led revenue (**£169,912.76**), while `PACK OF 72 RETRO SPOT CAKE CASES` led volume (**60,076 units**). Overall, **22.4% of SKUs (915 of 4,089)** drive **80%** of revenue. Meanwhile, Cherry Lights variants had **28.8%–35.3%** return-to-sales ratios, warranting packaging/quality review.
3. **Wholesale Concentration in Export Markets:** The **UK generates 86.21% (£8.45M)** of revenue. Among international markets (**13.79%, £1.35M**), `EIRE` (**£357,696** from just **3 customers**, AOV **£1,158**) and `Netherlands` (**£266,062**, AOV **£2,146**) exhibit clear B2B/wholesale profiles.
4. **Pareto & Churn Priorities:** Repeat buyers (`2+` orders, **67.0%**) generate **94.3%** of identified revenue, and **Champions** alone drive **65.15% (£5.63M)**. Meanwhile, **218 `Cannot Lose Them`** accounts (avg **£3,005** spend, **126.2 days** inactive) plus **667 `At Risk`** accounts hold **£1.23M** in retention opportunity.
5. **Operational Calendar Signal:** **Saturday** operated on **1 date only** (£9,803), and the 15 non-Saturday inactive days match Christmas/New Year, Easter, and UK Bank Holiday Mondays.

Read the complete evidence-backed report in [documentation/BUSINESS_INSIGHTS.md](documentation/BUSINESS_INSIGHTS.md).

---

## 12. How to Run the Python Analysis

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Place online_retail_II.xlsx in data/raw/ (from UCI ML Repository)

# 3. Run the modular pipeline end-to-end
python -m scripts.data_cleaning
python -m scripts.eda
python -m scripts.rfm_segmentation
python -m scripts.prepare_powerbi_data
python -m scripts.render_dashboard_previews

# 4. Run automated tests
pytest -v
```

You can also open and run [notebooks/retail_analysis.ipynb](notebooks/retail_analysis.ipynb) locally in Jupyter.

---

## 13. How to Open & Use the Power BI Dashboard

1. Open [dashboard/retail_sales_dashboard.pbix](dashboard/retail_sales_dashboard.pbix) directly in **Power BI Desktop** to explore all 3 interactive pages (`Executive Sales Overview`, `Customer Segmentation & Behavior`, and `Product & Geographical Performance`).
2. To rebuild or refresh from scratch, regenerate `powerbi/data/` (step 3 above) and follow [powerbi/POWER_BI_SETUP_GUIDE.md](powerbi/POWER_BI_SETUP_GUIDE.md), [powerbi/DATA_MODEL_GUIDE.md](powerbi/DATA_MODEL_GUIDE.md), [powerbi/DAX_MEASURES.md](powerbi/DAX_MEASURES.md), and [powerbi/DASHBOARD_DESIGN_GUIDE.md](powerbi/DASHBOARD_DESIGN_GUIDE.md).

---

## 14. Repository Structure

```text
retail-sales-customer-segmentation/
├── data/
│   ├── raw/                         # Raw UCI Excel dataset (gitignored) + README
│   └── processed/                   # Cleaned sales, cancellations & RFM CSVs (gitignored)
├── scripts/
│   ├── data_cleaning.py             # Modular cleaning, deduplication & audit report
│   ├── data_validation.py           # Reusable schema & referential integrity checks
│   ├── eda.py                       # Sales, product, geo, customer & time EDA + charts
│   ├── rfm_segmentation.py          # 10-segment RFM engine & segment summary
│   ├── prepare_powerbi_data.py      # Normalized Star Schema generator
│   └── render_dashboard_previews.py # 3-page dashboard blueprint renderer
├── notebooks/
│   └── retail_analysis.ipynb        # Executable end-to-end walkthrough notebook
├── outputs/
│   ├── eda_charts/                  # 8 annotated EDA & RFM charts (PNG)
│   ├── data_quality_report.csv      # Step-by-step cleaning audit log
│   ├── data_quality_summary.md      # Old-vs-new cleaning reconciliation
│   ├── rfm_segment_summary.csv      # Segment KPIs & business playbook
│   ├── eda_summary.json             # Machine-readable verified EDA metrics
│   └── business_insights.md         # Executive summary pointer
├── powerbi/
│   ├── data/                        # Star schema CSVs (fact_sales, dim_*, rfm_segments)
│   ├── DAX_MEASURES.md              # Documented DAX measure library
│   ├── DATA_MODEL_GUIDE.md          # Star schema ER diagram & relationship rules
│   ├── DASHBOARD_DESIGN_GUIDE.md    # 3-page wireframe & visual specs
│   ├── POWER_BI_SETUP_GUIDE.md      # Step-by-step Power BI Desktop instructions
│   └── theme.json                   # Executive BI color & typography theme
├── dashboard/
│   ├── retail_sales_dashboard.pbix  # Upgraded 3-page Star Schema Power BI report
│   ├── Sales Revenue Data.pbix      # Legacy Power BI file (preserved for audit)
│   ├── sales_overview.png           # Page 1 preview
│   ├── customer_segmentation.png    # Page 2 preview
│   └── product_geography.png        # Page 3 preview
├── documentation/
│   ├── PROJECT_AUDIT.md             # Phase 1 comprehensive audit
│   ├── BUSINESS_INSIGHTS.md         # Full 8-part evidence-backed insights report
│   └── FINAL_VALIDATION_REPORT.md   # Pipeline, test & artifact verification log
├── tests/
│   └── test_pipeline.py             # Pytest unit & integration test suite
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## 15. Limitations

- **Incomplete Final Month:** Transactions stop at `2010-12-09 20:01:00`, limiting December 2010 to 8 active days and preventing full-year YoY comparisons.
- **No Cost or Margin Data:** The dataset provides unit price and quantity only—COGS, shipping cost, and profit margins are unavailable, so insights measure **gross merchandise revenue**, not profit.
- **Guest Checkouts (`11.9%` of revenue):** Missing `Customer ID` rows cannot be tracked longitudinally in RFM.
- **No Campaign History:** Retention and win-back recommendations are hypotheses to validate via controlled A/B tests.

---

## 16. Future Improvements

- Extend ingestion to Sheet 1 (`Year 2010-2011`) of `online_retail_II.xlsx` for full 24-month YoY and cohort retention analysis.
- Add product-category taxonomy clustering (NLP/keyword tagging on `Description`) and market-basket association rules.
- Publish the 3-page `dashboard/retail_sales_dashboard.pbix` to Power BI Service with scheduled refresh.

---

**Author:** Mahendra Ankala
