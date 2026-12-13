# Power BI Dashboard Design Guide

## 1. Design System

- **Canvas Size (Unified):** `16:9` (`1280 × 720 px`) across all 3 pages (fixes the `1500×900` vs. `1280×720` mismatch in the legacy report).
- **Theme File:** `powerbi/theme.json`
- **Background & Surfaces:** Soft slate canvas (`#F1F5F9`), crisp white visual cards (`#FFFFFF`) with `1px` `#E2E8F0` border and `8px` corner radius.
- **Color Palette:**
  - Primary / Authority: Deep Navy (`#0F2942`)
  - Secondary / Accent: Teal (`#0D9488`) & Steel Blue (`#1F5A8A`)
  - Alert / Retention Risk: Amber (`#D97706`) & Coral (`#DC2626`)
- **Formatting Rules:**
  - Currency: `£#,##0.00` (cards/tables) or `£#,##0` (axis/data labels) — removes Indian comma grouping (`3,49,164.35`) seen in the legacy screenshots.
  - Percentages: `0.0%`
  - Visual Headers: Use clean native visual titles only (remove duplicate manual text boxes under charts).

---

## 2. Page-by-Page Blueprint

### Page 1: Executive Sales Overview
**Purpose:** Give management an immediate view of overall store revenue, order volume, seasonality, and key drivers.

- **Top Header & Slicers Bar:**
  - Title: `Retail Sales & Customer Analytics — Executive Overview`
  - Subtitle caveat: `Online Retail II (Dec 1, 2009 – Dec 9, 2010 | Excludes cancellations & non-merchandise fees)`
  - Slicers: `DimDate[Date]` (Between slider), `DimCountry[Country]` (Dropdown), `DimProduct[Description]` (Searchable dropdown)
- **KPI Card Row (5 Cards):**
  1. `Total Revenue` (`£9,805,718`)
  2. `Total Orders` (`20,573`)
  3. `Total Customers` (`4,285` identified)
  4. `Total Quantity` (`5,806,696`)
  5. `Average Order Value` (`£476.63`)
- **Visuals Grid:**
  1. **Monthly Revenue Trend (Line Chart):** Axis = `DimDate[YearMonth]` (sorted by `YearMonthSort`, fixing the legacy Dec 2009+2010 merge!), Y = `[Total Revenue]`, Tooltip = `[Month-over-Month Growth %]`, `[Revenue per Active Day]`.
  2. **Revenue by Country (Horizontal Bar Chart):** Axis = `DimCountry[Country]` (Top 10), X = `[Total Revenue]`, Tooltip = `[Country Revenue Contribution %]`, `[Total Orders]`.
  3. **Top 10 Products by Revenue (Horizontal Bar Chart):** Axis = `DimProduct[Description]` (Top N = 10 by `[Total Revenue]`), X = `[Total Revenue]`.
  4. **Revenue by Weekday (Column Chart):** Axis = `DimDate[DayOfWeek]` (sorted by `DayOfWeekNumber`), Y = `[Total Revenue]`, Subtitle note: `Saturday includes only 1 operating date`.
  5. **Monthly Revenue Contribution (Column Chart):** Axis = `DimDate[YearMonth]`, Y = `[Revenue per Active Day]` (shows true Dec 2010 daily run-rate £51.0K/day vs Nov £55.0K/day!).
  6. **Sales Performance Summary (Compact Table):** `DimDate[Quarter]`, `[Total Revenue]`, `[Total Orders]`, `[Average Order Value]`, `[Active Trading Days]`.

---

### Page 2: Customer Segmentation & Behavior
**Purpose:** Quantify customer value concentration and prioritize retention/win-back campaigns.

- **Top Header & Slicers Bar:**
  - Slicers: `DimCustomer[Segment]`, `DimCustomer[PrimaryCountry]`, `DimCustomer[RFM_Score]`
  - Page-level filter: `DimCustomer[IsIdentifiedCustomer] = TRUE()` (excludes `-1` Guest row)
- **KPI Card Row (5 Cards):**
  1. `Total RFM Customers` (`4,285`)
  2. `Champions Count` (`921`)
  3. `Loyal Customers Count` (`753`)
  4. `At-Risk Customers Count` (`885` combined At Risk + Cannot Lose Them, or show `At Risk` = 667 & `Cannot Lose Them` = 218 in matrix)
  5. `Identified Customer Revenue` (`£8,639,657`)
- **Visuals Grid:**
  1. **Customer Distribution by Segment (Donut Chart):** Legend = `DimCustomer[Segment]`, Values = `[Total RFM Customers]`.
  2. **Revenue Contribution by Segment (Horizontal Bar Chart):** Axis = `DimCustomer[Segment]`, X = `[Identified Customer Revenue]` (with `[Segment Revenue Contribution %]` data label).
  3. **Recency vs. Frequency (Scatter Plot):** X = `DimCustomer[Recency]`, Y = `DimCustomer[Frequency]`, Legend = `DimCustomer[Segment]`, Values = `DimCustomer[CustomerKey]`, Size = `DimCustomer[Monetary]`.
  4. **Average Monetary Value by Segment (Bar Chart):** Axis = `DimCustomer[Segment]`, X = `[Average Monetary Value]`.
  5. **Customer Segment Performance (Matrix):** Rows = `DimCustomer[Segment]`, Values = `[Total RFM Customers]`, `[Customer Segment %]`, `[Identified Customer Revenue]`, `[Segment Revenue Contribution %]`, `[Average Monetary Value]`, `[Average Recency Days]`, `[Average Purchase Frequency]`.
  6. **Top Customers by Monetary Value (Table):** `DimCustomer[CustomerIDLabel]`, `DimCustomer[PrimaryCountry]`, `DimCustomer[Segment]`, `DimCustomer[Recency]`, `DimCustomer[Frequency]`, `DimCustomer[Monetary]`.

---

### Page 3: Product & Geographical Performance
**Purpose:** Help category and regional managers identify top SKUs, volume drivers, and international expansion markets.

- **Top Header & Slicers Bar:**
  - Slicers: `DimCountry[Country]`, `DimProduct[Description]`, `DimDate[Date]`
- **KPI Card Row (4 Cards):**
  1. `Total Products Sold` (`DISTINCTCOUNT(FactSales[StockCode])` = `4,089`)
  2. `Total Countries` (`39` specified / `40` total)
  3. `Top Product Revenue` (`£169,913`)
  4. `Top Country Revenue` (`£8,453,995`)
- **Visuals Grid:**
  1. **Top 10 Products by Revenue (Horizontal Bar Chart):** `DimProduct[Description]` × `[Total Revenue]`.
  2. **Top 10 Products by Quantity (Horizontal Bar Chart):** `DimProduct[Description]` × `[Total Quantity]`.
  3. **International Revenue by Country (Bar Chart / Filled Map):** `DimCountry[Country]` (filter `RegionGroup = "International"` to prevent UK from squashing all other bars!) × `[Total Revenue]`.
  4. **Orders by Country (Bar Chart):** `DimCountry[Country]` (Top 10) × `[Total Orders]`.
  5. **Product Revenue Contribution (Table / Treemap):** `DimProduct[StockCode]`, `DimProduct[Description]`, `[Total Revenue]`, `[Product Revenue Contribution %]`, `[Product Revenue Rank]`.
  6. **Country-Level Sales Performance Matrix:** `DimCountry[RegionGroup]` → `DimCountry[Country]`, Values = `[Total Revenue]`, `[Country Revenue Contribution %]`, `[Total Orders]`, `[Total Customers]`, `[Average Order Value]`.
