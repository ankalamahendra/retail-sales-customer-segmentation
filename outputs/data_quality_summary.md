# Data Quality & Cleaning Summary

## 1. Old vs. New Cleaning Reconciliation

To maintain analytical transparency, the upgraded cleaning pipeline was benchmarked directly against the original notebook logic (`notebooks/retail_analysis.ipynb`).

| Metric | Legacy Notebook | Upgraded Pipeline | Difference |
|---|---:|---:|---:|
| Clean Transaction Rows | 511,565 | 502,476 | -9,089 |
| Gross Merchandise Revenue (£) | £10,305,892.02 | £9,805,717.60 | £-500,174.42 |
| Unique Orders (Invoices) | 20,951 | 20,573 | -378 |
| Identified Customers | 4,312 | 4,285 | -27 |
| Unique Merchandise SKUs | — | 4,089 | — |

- **SKU Description Standardization:** 406 `StockCode`s with multiple spelling/spacing variants were mapped to their most frequent canonical `Description`.
- **Cancellations Preserved Separately:** 10,206 cancelled line items (4,592 unique credit-note invoices, gross value £-629,855.37) were isolated in `data/processed/cancelled_orders.csv` for return-rate analysis.

## 2. Step-by-Step Audit Log

| Step | Rule | Action | Affected Rows | Remaining Rows | Revenue Impact (£) | Reason |
|---:|---|---|---:|---:|---:|---|
| 1 | Raw Dataset Loaded | Baseline | 525,461 | 525,461 | £9,539,484.63 | Loaded Sheet 0 ('Year 2009-2010') from online_retail_II.xlsx. |
| 2 | Invalid Dates or Numeric Fields | Removed | 0 | 525,461 | £0.00 | Ensures valid InvoiceDate, Quantity, and Price types before numerical filtering. |
| 3 | Cancelled Invoices (Prefix 'C') | Separated to cancelled_orders.csv | 10,206 | 515,255 | £-629,855.37 | Invoices starting with 'C' (4,592 unique credit notes) represent order cancellations/returns rather than completed gross sales. |
| 4 | Bad Debt Adjustments (Prefix 'A') | Removed | 3 | 515,252 | £-136,552.02 | Invoices starting with 'A' (StockCode 'B') represent back-office bad-debt write-offs with negative prices. |
| 5 | Non-Cancelled Negative/Zero Quantities | Removed | 2,121 | 513,131 | £0.00 | Non-cancelled rows with Quantity <= 0 (1,827 null Description; 294 warehouse notes like 'damages', 'lost', 'wet', 'MIA', all at Price £0.00). |
| 6 | Zero or Negative Prices | Removed | 1,566 | 511,565 | £0.00 | Rows with Price <= 0 represent complimentary items, unpriced entries, or manual zero-value postings. |
| 7 | Missing Product Descriptions | Removed | 0 | 511,565 | £0.00 | Drops any remaining positive-price sales lines lacking a product description. |
| 8 | Exact Duplicate Transactions | Removed | 6,835 | 504,730 | £34,129.36 | Removes identical repeated rows (same Invoice, StockCode, Description, Quantity, Timestamp, Price, Customer ID, Country) missed by the original notebook. |
| 9 | Test Product SKUs (TEST001, TEST002) | Removed | 10 | 504,720 | £226.00 | Removes internal QA/test transactions labeled 'This is a test product.'. |
| 10 | Postage, Carriage & Fee Codes (POST, DOT, C2, AMAZONFEE, BANK CHARGES) | Removed | 1,645 | 503,075 | £193,128.53 | Excludes shipping fees, marketplace commissions, and bank fees so product rankings reflect actual merchandise. |
| 11 | Manual & Accounting Adjustments (M, m, ADJUST, ADJUST2, D, S) | Removed | 599 | 502,476 | £272,690.53 | Excludes manual ledger postings ('Manual', 'Adjustment by john/Peter', 'Discount', 'SAMPLES'). |
| 12 | Missing Customer IDs (Guest/Unidentified Orders) | Retained & Flagged (Excluded from RFM) | 102,908 | 502,476 | £1,166,060.39 | Orders without Customer ID are valid retail sales but cannot be linked to individual customer profiles. |
| 13 | Micro-Price Add-On Item (PADS at £0.001) | Retained & Documented | 14 | 502,476 | £0.01 | 14 rows of 'PADS TO MATCH ALL CUSHIONS' priced at £0.001 each. |
| 14 | Unspecified Country Label | Retained & Documented | 306 | 502,476 | £6,186.22 | Transactions recorded with Country = 'Unspecified'. |

## 3. Key Caveats & Operational Notes

1. **Incomplete Final Month:** The raw dataset spans `2009-12-01` through `2010-12-09`. December 2010 contains only 9 days of data and must not be interpreted as a full-month demand drop.
2. **Saturday Operations:** Only 1 unique Saturday date appears in the dataset, indicating the business typically did not process orders on Saturdays.
3. **Unidentified Guest Orders:** Orders lacking `Customer ID` are retained in storewide sales analysis (`IsIdentifiedCustomer = False`) and excluded from customer-level RFM segmentation.
4. **Non-Merchandise Exclusions:** Separating `Manual`, `DOTCOM POSTAGE`, `POSTAGE`, `AMAZONFEE`, `ADJUST`, and `TEST001/002` prevents £466K+ of non-product postings from distorting Top Product rankings.
