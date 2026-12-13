# Power BI DAX Measures Library

All measures below are designed for the Star Schema documented in [DATA_MODEL_GUIDE.md](DATA_MODEL_GUIDE.md). Store them in a dedicated `_Measures` display table in Power BI Desktop, formatted with British Pound (`£#,##0.00` or `£#,##0`) and percentage (`0.0%`) format strings.

---

## 1. Sales KPIs

### `Total Revenue`
```dax
Total Revenue =
SUM(FactSales[TotalPrice])
```
- **Calculation:** Sums cleaned merchandise line-item revenue (`Quantity * UnitPrice`).
- **Where to use:** KPI cards on Page 1 & Page 3, trend charts, country/product breakdowns.
- **Assumptions & Limitations:** Represents gross completed merchandise revenue excluding cancelled invoices (`C`), bad-debt adjustments (`A`), postage/fees (`POST`, `DOT`, `C2`, `AMAZONFEE`), manual adjustments (`M`), and test SKUs. Does not subtract cost of goods (no cost data in dataset).

### `Total Orders`
```dax
Total Orders =
DISTINCTCOUNT(FactSales[Invoice])
```
- **Calculation:** Counts distinct invoice numbers in filter context.
- **Where to use:** Page 1 KPI card, Page 3 Orders by Country, AOV denominator.
- **Assumptions & Limitations:** Each unique non-cancelled `Invoice` represents one order.

### `Total Quantity`
```dax
Total Quantity =
SUM(FactSales[Quantity])
```
- **Calculation:** Sums total merchandise units sold.
- **Where to use:** Page 1 KPI card, Page 3 Top 10 Products by Quantity.
- **Assumptions & Limitations:** Units mix single items and multi-packs (e.g., pack of 72 cake cases counts as 1 unit if priced per pack).

### `Total Customers`
```dax
Total Customers =
CALCULATE(
    DISTINCTCOUNT(FactSales[CustomerKey]),
    DimCustomer[IsIdentifiedCustomer] = TRUE()
)
```
- **Calculation:** Counts unique identified customer accounts (`CustomerKey <> -1`) with sales in the active filter context.
- **Where to use:** Page 1 KPI card (`Total Customers`).
- **Assumptions & Limitations:** Excludes guest/unidentified orders (1,607 orders; £1,166,060.39) because guest checkouts cannot be deduplicated into unique individuals.

### `Average Order Value`
```dax
Average Order Value =
DIVIDE([Total Revenue], [Total Orders], 0)
```
- **Calculation:** Revenue per distinct invoice.
- **Where to use:** Page 1 KPI card and Country/Monthly tooltips.
- **Assumptions & Limitations:** Influenced by wholesale/B2B orders (especially EIRE and Netherlands).

### `Average Revenue per Customer`
```dax
Average Revenue per Customer =
VAR IdentifiedRev =
    CALCULATE([Total Revenue], DimCustomer[IsIdentifiedCustomer] = TRUE())
RETURN
    DIVIDE(IdentifiedRev, [Total Customers], 0)
```
- **Calculation:** Average spend across identified customers only (keeping numerator and denominator aligned).
- **Where to use:** Page 1 summary table, Page 2 tooltips.
- **Assumptions & Limitations:** Excludes guest revenue so guest spend does not inflate identified customer ARPU.

---

## 2. Time Intelligence

> **Prerequisite:** Mark `DimDate` as a Date Table (`DimDate[Date]`).

### `Previous Month Revenue`
```dax
Previous Month Revenue =
CALCULATE(
    [Total Revenue],
    DATEADD(DimDate[Date], -1, MONTH)
)
```
- **Calculation:** Shifts the active date filter back by 1 calendar month.
- **Where to use:** Monthly performance table and MoM tooltip on Page 1.
- **Assumptions & Limitations:** Blank in `2009-12` (first month of dataset). For `2010-12`, compares 9 days of Dec 2010 against full 30 days of Nov 2010 unless normalized by active trading days.

### `Month-over-Month Growth`
```dax
Month-over-Month Growth =
VAR PrevRev = [Previous Month Revenue]
RETURN
    IF(NOT ISBLANK(PrevRev), [Total Revenue] - PrevRev, BLANK())
```
- **Calculation:** Absolute £ change from prior month.
- **Where to use:** Page 1 Sales Performance Summary table / tooltips.

### `Month-over-Month Growth %`
```dax
Month-over-Month Growth % =
VAR PrevRev = [Previous Month Revenue]
RETURN
    DIVIDE([Total Revenue] - PrevRev, PrevRev)
```
- **Calculation:** Relative monthly percentage change.
- **Where to use:** Page 1 monthly trend tooltips & summary table.
- **Assumptions & Limitations:** `2010-12` shows `-71.5%` strictly due to partial coverage (Dec 1–9 only).

### `Active Trading Days` & `Revenue per Active Day` *(Create as 2 separate measures)*
```dax
Active Trading Days =
CALCULATE(
    DISTINCTCOUNT(FactSales[DateKey])
)
```

```dax
Revenue per Active Day =
DIVIDE([Total Revenue], [Active Trading Days], 0)
```
- **Calculation:** Normalizes monthly/quarterly revenue by days with recorded transactions.
- **Where to use:** Page 1 Monthly Revenue Contribution / tooltip to control for partial `2010-12` (£51.0K/day vs Nov £55.0K/day).

### `Previous Year Revenue` & `Year-over-Year Growth` *(Create as 2 separate measures)*
```dax
Previous Year Revenue =
CALCULATE(
    [Total Revenue],
    SAMEPERIODLASTYEAR(DimDate[Date])
)
```

```dax
Year-over-Year Growth % =
VAR PrevYr = [Previous Year Revenue]
RETURN
    IF(NOT ISBLANK(PrevYr), DIVIDE([Total Revenue] - PrevYr, PrevYr), BLANK())
```
- **Calculation:** Standard prior-year comparison via `SAMEPERIODLASTYEAR`.
- **Where to use:** Only valid when comparing partial `2010-12` (Dec 1–9, 2010) against `2009-12` (Dec 1–9, 2009), because `DimDate` spans `2009-12-01` to `2010-12-09`.
- **Assumptions & Limitations:** Full-year YoY requires loading Sheet 1 (`Year 2010-2011`) from `online_retail_II.xlsx`; for the current 12.3-month window, YoY is blank for Jan–Nov 2010.

---

## 3. Customer & RFM Analytics

> Use `DimCustomer[IsIdentifiedCustomer] = TRUE()` so `-1` (`Guest / Unidentified`) is excluded from RFM counts and percentages.

### `Total RFM Customers`
```dax
Total RFM Customers =
CALCULATE(
    COUNTROWS(DimCustomer),
    DimCustomer[IsIdentifiedCustomer] = TRUE()
)
```
- **Where to use:** Page 2 KPI card (`Total Identified Customers` = 4,285).

### Segment Count Measures *(Create each as a separate measure)*
```dax
Champions Count =
CALCULATE([Total RFM Customers], DimCustomer[Segment] = "Champions")
```

```dax
Loyal Customers Count =
CALCULATE([Total RFM Customers], DimCustomer[Segment] = "Loyal Customers")
```

```dax
At-Risk Customers Count =
CALCULATE(
    [Total RFM Customers],
    DimCustomer[Segment] IN { "At Risk", "Cannot Lose Them" }
)
```

```dax
Cannot Lose Them Count =
CALCULATE([Total RFM Customers], DimCustomer[Segment] = "Cannot Lose Them")
```

```dax
Lost Customers Count =
CALCULATE([Total RFM Customers], DimCustomer[Segment] = "Lost Customers")
```
- **Calculation:** Counts customers in each RFM tier (`At-Risk Customers Count` combines `At Risk` + `Cannot Lose Them` = 885 high-retention-priority customers, or filter `Segment = "At Risk"` individually = 667).
- **Where to use:** Page 2 KPI cards and retention summary cards.

### `Identified Customer Revenue`, `Customer Segment %` & `Segment Revenue Contribution %` *(Create as 3 separate measures)*
```dax
Identified Customer Revenue =
CALCULATE(
    [Total Revenue],
    DimCustomer[IsIdentifiedCustomer] = TRUE()
)
```

```dax
Customer Segment % =
DIVIDE(
    [Total RFM Customers],
    CALCULATE([Total RFM Customers], ALL(DimCustomer[Segment])),
    0
)
```

```dax
Segment Revenue Contribution % =
DIVIDE(
    [Identified Customer Revenue],
    CALCULATE([Identified Customer Revenue], ALL(DimCustomer[Segment])),
    0
)
```
- **Calculation:** Computes each segment's share of total identified customers and identified revenue (`Champions` = 21.5% of customers, 65.1% of identified revenue).
- **Where to use:** Page 2 Donut Chart, Revenue Contribution Bar Chart, and Customer Segment Performance Matrix.
- **Assumptions & Limitations:** Uses `ALL(DimCustomer[Segment])` so external slicers (such as Country) still apply while segment shares sum to 100%.

### `Average Monetary Value`, `Average Recency Days` & `Average Purchase Frequency` *(Create as 3 separate measures)*
```dax
Average Monetary Value =
CALCULATE(
    AVERAGE(DimCustomer[Monetary]),
    DimCustomer[IsIdentifiedCustomer] = TRUE()
)
```

```dax
Average Recency Days =
CALCULATE(
    AVERAGE(DimCustomer[Recency]),
    DimCustomer[IsIdentifiedCustomer] = TRUE()
)
```

```dax
Average Purchase Frequency =
CALCULATE(
    AVERAGE(DimCustomer[Frequency]),
    DimCustomer[IsIdentifiedCustomer] = TRUE()
)
```
- **Calculation:** Averages customer-level RFM metrics across `DimCustomer` rows in the current segment/filter context.
- **Where to use:** Page 2 Customer Segment Performance Matrix.
- **Assumptions & Limitations:** Do not sum `DimCustomer[Monetary]` alongside `FactSales[TotalPrice]` when `DimDate` or `DimProduct` slicers are active; `DimCustomer[Monetary]` is pre-computed full-period customer spend (`2009-12-01` – `2010-12-09`).

---

## 4. Product Analytics

### `Total Products Sold`
```dax
Total Products Sold =
DISTINCTCOUNT(FactSales[StockCode])
```
- **Calculation:** Counts distinct merchandise SKUs sold in the current filter context (`4,089` overall).
- **Where to use:** Page 3 KPI card (`Total Products Sold`).

### `Top Product Revenue`
```dax
Top Product Revenue =
MAXX(
    ALLSELECTED(DimProduct[StockCode]),
    [Total Revenue]
)
```
- **Calculation:** Returns the highest single-SKU revenue within the active filter selection (overall: `REGENCY CAKESTAND 3 TIER` at £169,912.76).
- **Where to use:** Page 3 KPI card (`Top Product Revenue`).

### `Product Revenue Contribution %`
```dax
Product Revenue Contribution % =
DIVIDE(
    [Total Revenue],
    CALCULATE([Total Revenue], ALLSELECTED(DimProduct)),
    0
)
```
- **Calculation:** Share of selected merchandise revenue contributed by each SKU.
- **Where to use:** Page 3 Product Revenue Contribution table/bar chart and tooltips.

### `Product Revenue Rank` & `Is Top 10 Product` *(Create as 2 separate measures)*
```dax
Product Revenue Rank =
IF(
    HASONEVALUE(DimProduct[StockCode]),
    RANKX(ALLSELECTED(DimProduct), [Total Revenue], , DESC, Dense),
    BLANK()
)
```

```dax
Is Top 10 Product =
IF([Product Revenue Rank] <= 10, 1, 0)
```
- **Calculation:** Dynamically ranks SKUs by `[Total Revenue]` under active Country/Date filters.
- **Where to use:** Page 1 & Page 3 Top 10 Product visuals (visual-level filter `Product Revenue Rank <= 10`).

---

## 5. Geographic Analytics

### `Total Countries` & `Top Country Revenue` *(Create as 2 separate measures)*
```dax
Total Countries =
CALCULATE(
    DISTINCTCOUNT(FactSales[CountryKey]),
    DimCountry[IsSpecified] = TRUE()
)
```

```dax
Top Country Revenue =
MAXX(
    ALLSELECTED(DimCountry[Country]),
    [Total Revenue]
)
```
- **Calculation:** Counts active specified countries (39 named countries + 1 `Unspecified` = 40 total labels) and returns top country revenue (UK = £8,453,994.79).
- **Where to use:** Page 3 KPI cards.

### `Country Revenue Contribution %`
```dax
Country Revenue Contribution % =
DIVIDE(
    [Total Revenue],
    CALCULATE([Total Revenue], ALLSELECTED(DimCountry)),
    0
)
```
- **Calculation:** Country's percentage share of revenue in current date/product context.
- **Where to use:** Page 3 Country-Level Sales Performance Matrix and tooltips.
