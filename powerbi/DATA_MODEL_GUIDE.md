# Power BI Data Model Guide (Star Schema)

## 1. Star Schema Architecture

The upgraded Power BI model replaces the original disconnected two-table design (`cleaned_retail_data` + `rfm_segments`) with a normalized **Star Schema** centered on `FactSales`:

```mermaid
erDiagram
    DimDate ||--o{ FactSales : "DateKey (1:M)"
    DimProduct ||--o{ FactSales : "StockCode (1:M)"
    DimCountry ||--o{ FactSales : "CountryKey (1:M)"
    DimCustomer ||--o{ FactSales : "CustomerKey (1:M)"
    DimCustomer ||--o| RFMSegments : "CustomerKey = Customer ID (1:1 optional)"

    FactSales {
        string Invoice
        int DateKey FK
        datetime InvoiceDate
        string StockCode FK
        int CustomerKey FK
        int CountryKey FK
        int Quantity
        float UnitPrice
        float TotalPrice
        bool IsIdentifiedCustomer
    }
    DimDate {
        int DateKey PK
        date Date
        int Year
        string Quarter
        string YearMonth
        int YearMonthSort
        string DayOfWeek
        bool IsPartialMonth
    }
    DimProduct {
        string StockCode PK
        string Description
        float AvgUnitPrice
        int TotalOrders
        int TotalUnitsSold
        float TotalRevenue
    }
    DimCountry {
        int CountryKey PK
        string Country
        string RegionGroup
        bool IsSpecified
    }
    DimCustomer {
        int CustomerKey PK
        string CustomerIDLabel
        bool IsIdentifiedCustomer
        string PrimaryCountry
        string Segment
        string RFM_Score
        int R_Score
        int F_Score
        int M_Score
        int Recency
        int Frequency
        float Monetary
    }
    RFMSegments {
        int Customer_ID PK
        int Recency
        int Frequency
        float Monetary
        string Segment
        string RFM_Score
    }
```

---

## 2. Table Specifications & Grain

| Table | Role | File | Rows | Grain | Primary Key |
|---|---|---|---:|---|---|
| `FactSales` | Fact | `powerbi/data/fact_sales.csv` | 502,476 | One cleaned merchandise line item (`Invoice` + `StockCode` line) | Composite transaction line |
| `DimDate` | Dimension | `powerbi/data/dim_date.csv` | 374 | One calendar day (`2009-12-01` – `2010-12-09`) | `DateKey` (`YYYYMMDD`) |
| `DimProduct` | Dimension | `powerbi/data/dim_product.csv` | 4,089 | One unique merchandise SKU | `StockCode` |
| `DimCountry` | Dimension | `powerbi/data/dim_country.csv` | 40 | One shipping/billing country | `CountryKey` |
| `DimCustomer` | Dimension | `powerbi/data/dim_customer.csv` | 4,286 | One identified customer (`Customer ID`) + explicit `-1` Guest row | `CustomerKey` |
| `RFMSegments` | Analytical Dim (Optional) | `powerbi/data/rfm_segments.csv` | 4,285 | One identified customer with RFM metrics & segment | `Customer ID` |

> **Design Note on `DimCustomer` vs. `RFMSegments`:**  
> `DimCustomer` already includes all RFM attributes (`Segment`, `RFM_Score`, `Recency`, `Frequency`, `Monetary`) for the 4,285 identified customers **plus** row `-1` (`Guest / Unidentified`). In Power BI Desktop, you can either:
> - **Option A (Recommended):** Use `DimCustomer` directly for both Page 1 and Page 2 (filtering `DimCustomer[IsIdentifiedCustomer] = TRUE()` on Page 2), keeping `rfm_segments.csv` as an audit/export reference; **OR**
> - **Option B:** Load `rfm_segments.csv` alongside `DimCustomer` with a `1:1` single-direction filter (`RFMSegments[Customer ID]` → `DimCustomer[CustomerKey]`), never relating `RFMSegments` directly to `FactSales` to avoid ambiguous paths.

---

## 3. Relationships & Preventing Double-Counting

| From (One) | To (Many) | Cardinality | Cross-Filter Direction | Why It Matters |
|---|---|---|---|---|
| `DimDate[DateKey]` | `FactSales[DateKey]` | `1 : *` | Single (`DimDate` → `FactSales`) | Enables clean time intelligence; `YearMonth` sorted by `YearMonthSort` prevents merging Dec 2009 and Dec 2010. |
| `DimProduct[StockCode]` | `FactSales[StockCode]` | `1 : *` | Single (`DimProduct` → `FactSales`) | Canonicalized `Description` guarantees zero duplicate `StockCode` keys. |
| `DimCountry[CountryKey]` | `FactSales[CountryKey]` | `1 : *` | Single (`DimCountry` → `FactSales`) | Keeps transaction-level country attribution accurate even if a customer orders from multiple regions. |
| `DimCustomer[CustomerKey]` | `FactSales[CustomerKey]` | `1 : *` | Single (`DimCustomer` → `FactSales`) | Explicit `-1` Guest key preserves referential integrity for the 102,908 guest line items without creating Power BI `(Blank)` rows. |

### How Double-Counting Is Prevented
1. **No many-to-many or bi-directional relationships:** All filters flow strictly from Dimension → `FactSales`.
2. **Order count uses `DISTINCTCOUNT(FactSales[Invoice])`:** Multiple line items sharing the same invoice number count as **1 order**, never N orders.
3. **Revenue comes exclusively from `FactSales[TotalPrice]` (or `SUMX`)** on Sales Overview pages — never summing `DimCustomer[Monetary]` together with `FactSales[TotalPrice]`.
4. **Mark `DimDate` as Date Table** using `DimDate[Date]` in Power BI Desktop (`Table tools` → `Mark as date table`) and disable Auto Date/Time in `Options` → `Data Load`.
