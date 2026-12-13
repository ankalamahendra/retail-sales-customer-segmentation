# Power BI Desktop Setup & Upgrade Guide

Follow these exact steps in **Power BI Desktop** to build or upgrade `dashboard/Sales Revenue Data.pbix` using the validated Star Schema exports.

---

## Step 1: Prepare & Verify Data Files
Run the Python pipeline from the repository root if you haven't already:
```bash
python -m scripts.data_cleaning
python -m scripts.rfm_segmentation
python -m scripts.prepare_powerbi_data
```
Verify these CSVs exist in `powerbi/data/`:
- `fact_sales.csv` (502,476 rows)
- `dim_date.csv` (374 rows)
- `dim_product.csv` (4,089 rows)
- `dim_country.csv` (40 rows)
- `dim_customer.csv` (4,286 rows)

---

## Step 2: Configure Power BI Settings & Load Tables
> **Important:** Start from a **new blank report** (`File` → `New`) rather than opening the legacy `Sales Revenue Data.pbix`. The legacy `.pbix` still points to old `C:\Users\ankal\Downloads\cleaned_retail_data.csv` and `rfm_segments.csv` paths, which causes Power BI's transactional refresh to roll back any newly added tables if those old queries fail. (If editing the legacy `.pbix`, open **Transform data** and delete the old `cleaned_retail_data` and `rfm_segments` queries before clicking **Close & Apply**.)

1. Open **Power BI Desktop** (`File` → `New` → `Blank report`), then go to `File` → `Options and settings` → `Options` → `Current File` → `Data Load`.
2. **Uncheck** `Auto date/time` (we use `DimDate` for clean time intelligence).
3. Set `Regional Settings` → `Locale for import` to **English (United Kingdom)** so currency defaults to `£` and commas format cleanly (`1,234,567.89`).
4. Click **Get Data** → **Text/CSV** and load all 5 tables (`fact_sales`, `dim_date`, `dim_product`, `dim_country`, `dim_customer`).
5. In **Power Query Editor**, verify column types:
   - `FactSales`: `DateKey` (Whole Number), `CustomerKey` (Whole Number), `CountryKey` (Whole Number), `Quantity` (Whole Number), `UnitPrice` & `TotalPrice` (Decimal Number), `InvoiceDate` (Date/Time), `IsIdentifiedCustomer` (True/False).
   - `DimDate`: `DateKey` (Whole Number), `Date` (Date), `YearMonthSort` (Whole Number).
   - `DimCustomer`: `CustomerKey` (Whole Number), `IsIdentifiedCustomer` (True/False), `Monetary` (Decimal Number).

---

## Step 3: Build Star Schema Relationships
1. Switch to **Model View** and verify or create these 4 **One-to-Many (`1:*`)**, **Single** cross-filter direction relationships:
   - `DimDate[DateKey]` → `FactSales[DateKey]`
   - `DimProduct[StockCode]` → `FactSales[StockCode]`
   - `DimCountry[CountryKey]` → `FactSales[CountryKey]`
   - `DimCustomer[CustomerKey]` → `FactSales[CustomerKey]`
2. Select `DimDate` → **Table tools** → **Mark as date table** → choose `DimDate[Date]`.
3. Select `DimDate[YearMonth]` → **Column tools** → **Sort by column** → `YearMonthSort`.
4. Select `DimDate[DayOfWeek]` → **Column tools** → **Sort by column** → `DayOfWeekNumber`.

---

## Step 4: Apply Theme & Create `_Measures` Table
1. Go to **View** → **Themes** dropdown → **Browse for themes** → select `powerbi/theme.json`.
2. Go to **Home** → **Enter Data** → name the table `_Measures` → click **Load**.
3. Copy each DAX formula from [DAX_MEASURES.md](DAX_MEASURES.md) into `_Measures` (`New measure`), and set format strings:
   - Revenue / Monetary / AOV measures: `£#,##0.00` (or `£#,##0` on cards)
   - Counts (`Total Orders`, `Total Customers`, `Total Quantity`): `#,##0`
   - Percentages (`MoM Growth %`, `Segment Revenue Contribution %`, etc.): `0.0%`

---

## Step 5: Assemble the 3 Dashboard Pages
Follow the exact layout, slicers, KPI cards, and chart bindings in [DASHBOARD_DESIGN_GUIDE.md](DASHBOARD_DESIGN_GUIDE.md):
1. **Page 1:** `Executive Sales Overview`
2. **Page 2:** `Customer Segmentation` (apply page-level filter `DimCustomer[IsIdentifiedCustomer] = TRUE`)
3. **Page 3:** `Product & Geography`

---

## Step 6: Validate Totals Against Python Pipeline
After building the visuals (with no slicers selected), verify these exact numbers appear:
- **Total Revenue:** `£9,805,717.60`
- **Total Orders:** `20,573`
- **Total Quantity:** `5,806,696`
- **Total Customers (Identified):** `4,285`
- **Average Order Value:** `£476.63`
- **Champions Count / Revenue:** `921` customers / `£5,628,556.11` (65.1% of identified revenue)
- **Top Product:** `REGENCY CAKESTAND 3 TIER` (`£169,912.76`)
- **Top Country:** `United Kingdom` (`£8,453,994.79`)

Save the updated workbook to `dashboard/retail_sales_dashboard.pbix` (or update `dashboard/Sales Revenue Data.pbix`) and export clean page screenshots (`File` → `Export` → `PDF` or full-screen `View` → `Actual size` captures) to `dashboard/`.
