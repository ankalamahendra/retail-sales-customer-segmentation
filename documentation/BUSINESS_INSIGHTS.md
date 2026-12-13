# Business Insights & Strategic Recommendations Report

**Scope:** Clean merchandise transactions from UCI Online Retail II (`Year 2009-2010`, Dec 1, 2009 – Dec 9, 2010): **502,476 line items**, **20,573 unique orders**, **5,806,696 units sold**, **£9,805,717.60 gross merchandise revenue**, **4,285 identified customers**, and **4,089 active SKUs** across **40 country labels**.  
**Important Note on Financial Terminology:** All monetary metrics represent **gross merchandise revenue** (excluding cancelled credit notes, postage/fees, manual accounting adjustments, and test records). The dataset does not contain product cost (COGS), shipping expense, or marketing spend, so **profitability and ROI cannot be calculated directly**.

---

## Executive Summary

1. **Strong Q4 Holiday Seasonality:** Monthly revenue averaged **£640K–£697K** during Jan–Aug 2010 before surging **+28.9% in September (£869,277.16)**, **+25.9% in October (£1,094,563.63)**, and peaking at **£1,429,751.84 in November 2010** (**14.58%** of full-period revenue).
2. **Severe Customer Pareto Concentration:** Just **21.49% of identified customers (`921` Champions)** generate **65.15% of identified revenue (£5,628,556.11)**; overall, the **top 20% of customers drive 73.38%** of identified spend.
3. **High-Value Churn Risk:** **`218` Cannot Lose Them** customers average **£3,005.23** lifetime spend and **5.91 orders**, yet have gone **126.2 days** without purchasing—representing **£655,140.27** in at-risk historical revenue.
4. **SKU Concentration & Return Hotspots:** **22.38% of SKUs (915 of 4,089)** generate **80%** of merchandise revenue, while certain lighting/novelty lines (e.g., `WHITE CHERRY LIGHTS` at **35.28%** return-to-sales ratio) drive disproportionate cancellations.
5. **UK Core + Wholesale International Hubs:** The **United Kingdom** generates **86.21% (£8,453,994.79)** of revenue, while **EIRE (£357,696.08 from 3 accounts, AOV £1,157.59)** and **Netherlands (£266,061.67 from 22 accounts, AOV £2,145.66)** behave like high-volume wholesale/B2B hubs.

---

## Detailed Business Investigation

### Insight 1: Which Months Generate the Highest Revenue & What Seasonal Pattern Exists?
1. **Business Question:** Which months and quarters drive peak sales, and is December 2010's apparent drop a real demand decline?
2. **Data Used:** `cleaned_retail_data.csv` (`InvoiceDate`, `Invoice`, `TotalPrice`).
3. **Analytical Method:** Monthly and quarterly aggregation (`YearMonth`, `YearQuarter`), Month-over-Month (MoM) growth rates, and normalization by active trading days (`Revenue / Unique Active Days`).
4. **Calculated Result:**
   - **Peak Month:** **November 2010** at **£1,429,751.84** (**2,719 orders**, **+30.62% MoM**, **£54,990.46/active day**).
   - **Q4 Surge:** Sep–Nov 2010 climbed consecutively (**£869.3K → £1,094.6K → £1,429.8K**). `2010 Q4` (through Dec 9) already reached **£2,932,320.40** across 60 active days (**£48,872.01/day** vs. `2010 Q1` £25,493.88/day).
   - **Trough Month:** **February 2010** at **£537,926.70** (**£22,413.61/day**).
   - **December 2010 Caveat:** Recorded **£408,004.93** (**-71.46% MoM**), but spans **only 8 active days (Dec 1–9)**. On a daily run-rate basis, Dec 2010 averaged **£51,000.62/active day**—the second-highest daily pace of the entire dataset!
5. **Interpretation:** Demand is strongly seasonal around Q4 gift-buying and spring restocking (`2010-03` jumped **+41.61% MoM** to £761,748.53).
6. **Business Impact:** Inventory and fulfillment capacity must scale ~2.1× from Q1/Q2 baseline (~£26K/day) to Q4 peak (~£55K/day).
7. **Recommended Action:** Pre-position safety stock for top seasonal SKUs by August and schedule warehouse staffing ramps for September–December.
8. **Limitation:** Full year-over-year comparison is only partially observable because data ends Dec 9, 2010.

---

### Insight 2: Which Products Drive Revenue, Volume, and Returns?
1. **Business Question:** Which SKUs contribute the most revenue and units once non-product fees (`Manual`, `POSTAGE`) are removed, and how concentrated is the catalog?
2. **Data Used:** `cleaned_retail_data.csv` and `cancelled_orders.csv` (excluding non-product StockCodes).
3. **Analytical Method:** SKU-level aggregation (`StockCode`, canonical `Description`), cumulative Pareto curve, and cancelled credit-note value comparison.
4. **Calculated Result:**
   - **Top Revenue SKU:** `REGENCY CAKESTAND 3 TIER` (`22423`) generated **£169,912.76** (**1.73%** of total revenue, **13,685 units**, **2,019 orders**), followed by `WHITE HANGING HEART T-LIGHT HOLDER` (`85123A`, **£160,345.63**, **58,691 units**).
   - **Top Volume SKU:** `PACK OF 72 RETRO SPOT CAKE CASES` (`21212`) led units sold at **60,076 units** (**£31,702.35**).
   - **Pareto Concentration:** **273 SKUs (6.7%)** drive **50%** of revenue, and **915 SKUs (22.4%)** drive **80%** of revenue; meanwhile **159 SKUs** generated **under £10** each across the entire year.
   - **Return Hotspots:** Merchandise cancellations totaled **£247,901.37** (**209,862 units**). `REGENCY CAKESTAND 3 TIER` had the highest cancelled value (**£7,027.05**, 4.14% of sales), while lighting lines showed unusually high return ratios: `WHITE CHERRY LIGHTS` (**£6,367.10**, **35.28%**), `LIGHT PINK CHERRY LIGHTS` (**31.87%**), and `PINK CHERRY LIGHTS` (**28.83%**), plus `SMALL FAIRY CAKE FRIDGE MAGNETS` (**53.03%** across 2 bulk credit notes).
5. **Interpretation:** Excluding non-product postings revealed true retail hero SKUs, while return analysis uncovered quality/breakage risk in fragile cherry lights and ceramic cake stands.
6. **Business Impact:** Long-tail dead stock ties up warehouse space, while high return rates on cherry lights erode net margin and shipping costs.
7. **Recommended Action:** Audit packaging/supplier quality on the Cherry Lights product family, bundle low-margin high-volume cake cases with higher-ticket cake stands, and review the 159 sub-£10 SKUs for rationalization.
8. **Limitation:** Cancelled invoices (`C` prefix) may include order edits/re-bookings as well as physical returns, and product margins are unknown.

---

### Insight 3: Which Countries Are the Strongest Markets?
1. **Business Question:** How dependent is the business on the UK, and where are the strongest international opportunities?
2. **Data Used:** `cleaned_retail_data.csv` (`Country`, `TotalPrice`, `Invoice`, `Customer ID`).
3. **Analytical Method:** Country-level aggregation of revenue, order share, identified customer counts, and AOV.
4. **Calculated Result:**
   - **United Kingdom:** **£8,453,994.79** (**86.21%** of revenue), **19,053 orders** (**92.61%**), **3,953 identified customers**, **AOV £443.71**.
   - **International Markets (38 named countries + Unspecified):** **£1,351,722.81** (**13.79%** of revenue), **1,520 orders**.
   - **Top 4 Export Markets:** `EIRE` (**£357,696.08**, 309 orders, **3 customers**, AOV **£1,157.59**), `Netherlands` (**£266,061.67**, 124 orders, **22 customers**, AOV **£2,145.66**), `Germany` (**£182,889.93**, 325 orders, 67 customers, AOV **£562.74**), and `France` (**£132,257.71**, 227 orders, 45 customers, AOV **£582.63**).
5. **Interpretation:** `EIRE` and `Netherlands` have 2.6×–4.8× higher AOV than the UK and very few accounts, indicating concentrated B2B/wholesale buyers, whereas `Germany` and `France` show broader multi-customer adoption.
6. **Business Impact:** Heavy reliance on 3 Irish accounts creates key-account concentration risk, while Germany/France represent scalable European retail demand.
7. **Recommended Action:** Assign dedicated B2B account management to EIRE and Netherlands wholesale buyers, and test localized merchandising/shipping tiers in Germany and France.
8. **Limitation:** **306 line items (£6,186.22)** carry `Country = 'Unspecified'`; international shipments may also involve third-party forwarders.

---

### Insight 4: How Concentrated Is Revenue Among High-Value Customers?
1. **Business Question:** How much revenue comes from identified repeat buyers versus one-time shoppers and top-tier VIPs?
2. **Data Used:** `cleaned_retail_data.csv` and `rfm_customer_segments.csv`.
3. **Analytical Method:** Customer-level Pareto ranking, repeat-vs-one-time split, and 10-segment RFM quintile model (`Reference Date = 2010-12-10 20:01:00`).
4. **Calculated Result:**
   - **Identified vs. Guest Split:** **4,285 identified customers** account for **£8,639,657.21 (88.11%)**; **1,607 guest orders** (102,908 lines) account for **£1,166,060.39 (11.89%)**.
   - **Spend Skew:** Mean identified customer spend is **£2,016.26**, while median spend is **£692.24**—driven by extreme wholesale outliers (top customer `18102` spent **£349,164.35** across 89 orders).
   - **Pareto Concentration:** Top **10%** of customers generate **59.75%** of identified revenue; top **20%** generate **73.38%**.
   - **Champions Segment:** **921 Champions (21.49% of customers)** generate **£5,628,556.11 (65.15% of identified revenue)** with an average of **11.58 orders** and **13.6 days** recency.
5. **Interpretation:** Retention of top-quintile buyers is vastly more impactful on revenue than broad one-time acquisition.
6. **Business Impact:** Losing even a small fraction of Champions disproportionately damages top-line revenue.
7. **Recommended Action:** Implement formal VIP account retention, priority fulfillment, and early-access seasonal previews for Champions; encourage guest checkouts (`£1.17M`) to register accounts via post-purchase incentives.
8. **Limitation:** Guest orders cannot be deduplicated across multiple purchases by the same unlogged shopper.

---

### Insight 5: Which Customers Are At Risk & Which Segments Need Retention Campaigns?
1. **Business Question:** Which previously valuable cohorts are lapsing, and how should marketing prioritize retention?
2. **Data Used:** `rfm_customer_segments.csv` & `rfm_segment_summary.csv`.
3. **Analytical Method:** 10-segment RFM rule mapping separating high-tier lapsed buyers (`Cannot Lose Them`: `R<=2, F>=4, M>=4`) from mid-tier lapsed (`At Risk`: `R<=2, F>=3 or M>=3`) and cooling mid-recency buyers (`Customers Needing Attention`: `R=3`).
4. **Calculated Result:**
   - **Cannot Lose Them:** **218 customers (5.09%)** generating **£655,140.27 (7.58%)**, averaging **£3,005.23** spend and **5.91 orders**, inactive for an average of **126.2 days**.
   - **At Risk:** **667 customers (15.57%)** generating **£576,815.19 (6.68%)**, averaging **£864.79** spend and **164.4 days** recency.
   - **Combined Win-Back Opportunity:** **885 lapsed repeat/high-value customers** represent **£1,231,955.46 (14.26% of identified revenue)**.
   - **Early-Warning Cohort:** **401 Customers Needing Attention** (avg **53.3 days** recency) can be nudged before slipping into `R<=2`.

| Customer Segment | Customers (%) | Revenue (£ / %) | Avg Spend | Avg Recency | Avg Orders | Business Interpretation | Recommended Action (To Test) |
|---|---:|---:|---:|---:|---:|---|---|
| **Champions** | 921 (21.5%) | £5,628,556 (65.2%) | £6,111 | 13.6d | 11.6 | Recent, frequent, highest-spending buyers | VIP perks, early seasonal access, referral program |
| **Loyal Customers** | 753 (17.6%) | £1,196,887 (13.9%) | £1,589 | 37.1d | 4.2 | Consistent repeat buyers with strong spend | Tiered loyalty benefits, category cross-sell bundles |
| **Cannot Lose Them** | 218 (5.1%) | £655,140 (7.6%) | £3,005 | 126.2d | 5.9 | Elite high-spend/frequency buyers gone quiet | Urgent personal/account outreach & tailored win-back |
| **At Risk** | 667 (15.6%) | £576,815 (6.7%) | £865 | 164.4d | 2.3 | Lapsed mid-value repeat buyers | A/B test targeted win-back email flows |
| **Customers Needing Attention** | 401 (9.4%) | £170,678 (2.0%) | £426 | 53.3d | 1.4 | Mid-recency buyers starting to drift | Personalized restock alerts & time-limited nudge |
| **Potential Loyalists** | 365 (8.5%) | £165,463 (1.9%) | £453 | 19.1d | 1.9 | Recent multi-order shoppers building habit | Second/third-order threshold perks |
| **Lost Customers** | 545 (12.7%) | £120,861 (1.4%) | £222 | 270.2d | 1.1 | Longest-inactive, single-order low spenders | Suppress high-cost outreach; low-cost sunset flow |
| **Hibernating** | 276 (6.4%) | £62,556 (0.7%) | £227 | 115.9d | 1.1 | Low-frequency, low-spend inactive buyers | Low-cost seasonal catalog blasts only |
| **Promising Customers** | 89 (2.1%) | £43,987 (0.5%) | £494 | 25.8d | 1.0 | Recent single-order shoppers (R=4, F=1) | Curated bestseller recommendations |
| **New Customers** | 50 (1.2%) | £18,715 (0.2%) | £374 | 8.6d | 1.0 | Most recent newcomers (R=5, F=1) | Onboarding welcome series to drive 2nd order |

5. **Limitation:** Because no prior campaign experiment dataset exists in the repository, expected conversion lift from win-back offers should be validated via controlled A/B tests rather than assumed.

---

### Insight 6: What Patterns Appear in Purchase Frequency?
1. **Business Question:** How does revenue scale with order frequency across one-time versus repeat buyers?
2. **Data Used:** `cleaned_retail_data.csv` (`Customer ID`, `Invoice`, `TotalPrice`).
3. **Analytical Method:** Grouping identified customers into frequency tiers (`1`, `2`, `3–5`, `6–10`, `11+` orders).
4. **Calculated Result:**
   - **Repeat Customers (`2+` orders):** **2,872 customers (67.02%)** generate **£8,143,528.84 (94.26% of identified revenue)**.
   - **One-Time Buyers (`1` order):** **1,413 customers (32.98%)** generate only **£496,128.37 (5.74% of identified revenue)**.
   - **Power Buyers (`11+` orders):** Just **329 customers (7.68%)** generate **£4,219,073.20 (48.83% of identified revenue)**.
5. **Interpretation:** Converting a buyer from 1 order to 3+ orders dramatically increases cumulative value, while the `11+ orders` wholesale/super-loyal tier anchors nearly half of identified revenue.
6. **Recommended Action:** Focus acquisition onboarding on securing a second purchase within 30 days (`New Customers` & `Promising Customers`).

---

### Insight 7: What Operational Calendar & Transaction Anomalies Exist?
1. **Business Question:** Are weekday drops or zero-sales dates driven by customer demand or operational schedules?
2. **Data Used:** `cleaned_retail_data.csv` (`InvoiceDate`, `DayOfWeek`, `TotalPrice`).
3. **Analytical Method:** Calendar completeness audit across all 374 days (`2009-12-01` – `2010-12-09`) and weekday daily run-rates.
4. **Calculated Result:**
   - **Saturday Operations:** **Saturday** recorded only **£9,803.05 (30 orders)** across **1 single operating date** out of ~53 weeks.
   - **Peak Weekday:** **Thursday** led at **£1,976,378.28 (4,205 orders; £38,007.27/operating day)**, followed by **Tuesday (£1,876,761.08)** and **Monday (£1,785,742.88)**.
   - **Holiday/Closure Gaps:** Out of 67 inactive calendar days, 52 were Saturdays and **15 were non-Saturday closures**: Christmas/New Year closure (`2009-12-24` to `2010-01-01`, plus `2010-01-03`), Easter (`2010-04-02`, `04-04`, `04-05`), and UK Bank Holiday Mondays (`2010-05-03`, `2010-05-31`, `2010-08-30`).
   - **Peak Single Trading Day:** **Monday, `2010-11-15`** reached **£103,336.35**.
5. **Interpretation:** Near-zero Saturday revenue and periodic Monday dips reflect warehouse/office operating calendars and UK public holidays—not weak customer demand.

---

## Chart-by-Chart Analytical Guide (`outputs/eda_charts/`)

| Chart | What It Shows | Main Finding | Why It Matters | Recommended Action |
|---|---|---|---|---|
| `01_monthly_revenue_and_mom_growth.png` | Monthly revenue & MoM % changes (Dec 2009–Dec 2010*) | Sep–Nov surged +29%/+26%/+31% to £1.43M peak; Dec 2010* (-71.5%) reflects 9 days only | Prevents misreading partial Dec data as a demand crash | Plan peak inventory & staffing for Sep–Nov |
| `02_quarterly_and_seasonal_revenue.png` | Quarterly revenue & daily run-rate per active day | Dec 2010 averaged £51.0K/day (2nd highest behind Nov £55.0K/day) | Reveals true December holiday velocity | Use daily run-rate KPIs for partial periods |
| `03_top_products_revenue_and_quantity.png` | Top 10 merchandise SKUs by £ and units | `REGENCY CAKESTAND 3 TIER` (£169.9K) leads revenue; `PACK OF 72 CAKE CASES` (60.1K) leads units | Separates high-ticket revenue drivers from high-volume traffic drivers | Bundle high-volume accessories with hero SKUs |
| `04_product_pareto_and_returns.png` | Cumulative SKU Pareto curve & top cancelled SKUs | 22.4% of SKUs drive 80% of revenue; Cherry Lights have 29%–35% return ratios | Highlights margin leakage from returns and long-tail clutter | Inspect Cherry Lights quality/packaging; prune dead SKUs |
| `05_geographical_performance.png` | Top 10 international markets by revenue & orders | UK = 86.2%; EIRE (£358K, 3 cust) & Netherlands (£266K, 22 cust) show wholesale AOVs | Distinguishes concentrated B2B hubs from broad retail markets | Assign B2B account managers to EIRE/Netherlands |
| `06_customer_behavior_analysis.png` | Frequency buckets vs. revenue & log spend distribution | 7.7% buying 11+ times drive 48.8% of revenue; mean (£2,016) > 2.9× median (£692) | Quantifies extreme right-skew and repeat-buyer leverage | Prioritize 2nd-order conversion for 1-time buyers |
| `07_weekday_and_daily_trends.png` | Weekday totals (with operating days) & daily series | Thursday peaks (£1.98M); Saturday operated 1 day only; peak day Nov 15 (£103.3K) | Separates operational schedule from shopper behavior | Align promos to Mon–Thu peak dispatch windows |
| `08_rfm_segments_overview.png` | 10 RFM segments: customer % vs. revenue % & R-vs-F scatter | Champions (21.5%) drive 65.2% of rev; 218 Cannot Lose Them hold £655K at risk | Gives marketing a clear, prioritized retention map | Launch segmented win-back A/B tests for Cannot Lose & At Risk |
