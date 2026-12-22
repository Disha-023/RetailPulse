# RetailPulse — Comprehensive Project Documentation

**Project Title:** RetailPulse – Product Mix and Basket Analytics Engine  
**Tagline:** Product Intelligence. Smarter Retail Decisions.  
**Audit & Documentation Date:** December 22, 2026

---

## 1. Project Introduction

RetailPulse is an end-to-end retail Business Intelligence solution that transforms transactional line-item sales records into actionable insights across revenue performance, SKU/category mix, market basket associations, temporal demand patterns, and promotional profitability. The project combines relational star-schema modeling (SQL), association rule mining (`mlxtend` Apriori in Python), precomputed summary datasets, an existing Power BI dashboard, and a standalone 6-module interactive Streamlit + Plotly web application.

## 2. Problem Statement

Retail managers frequently struggle to answer core merchandising questions from disconnected raw transaction tables:
- Which products and categories drive revenue versus gross profit margin?
- How do returns, discounts, and promotional campaigns affect net profitability?
- Which products are repeatedly purchased together (cross-selling and bundling opportunities)?
- How does demand vary across months, quarters, and days of the week?

Without an integrated analytical pipeline and accessible BI dashboard, these decisions rely on manual spreadsheets or intuition.

## 3. Objectives

1. Design a normalized star-schema analytics data model with explicit keys, constraints, and data-quality checks.
2. Produce a clean, reconciled, line-level transformed retail dataset covering completed and cancelled orders.
3. Build a reproducible market basket analysis engine identifying frequent product combinations using support, confidence, and lift.
4. Deliver an interactive, self-contained product analytics dashboard supporting non-technical retail managers without requiring Power BI licenses.
5. Evaluate observed temporal patterns and promotional discount effectiveness strictly from verified data.

## 4. Existing System vs. Proposed System

| Aspect | Existing / Manual Approach | RetailPulse Proposed System |
| --- | --- | --- |
| Data Storage | Separate flat CSV exports | Star-schema warehouse (`dim_*` + `fact_sales`) and reconciled transformed table |
| KPI Reporting | Static/manual spreadsheets | Automated, reconciled KPIs cached in Streamlit with live CSV exports |
| Basket Discovery | Ad-hoc order inspection | Precomputed Apriori (`68` multi-item rules) and 1-to-1 pair (`132` rules) explorer + cross-sell selector |
| Promotion Tracking | Unlinked discount columns | Confirmed `promo_id` linkage with Gross-to-Profit waterfall and baseline comparison |
| Accessibility | Desktop BI tool dependency | Browser-based Streamlit + Plotly web app launchable via one command |

## 5. Technology Stack

- **Data Warehousing & SQL:** PostgreSQL-dialect SQL (`02_SQL_Scripts/` — DDL, upserts, referential integrity checks)
- **Data Processing & Association Analysis:** Python `3.13`, Pandas `3.0.3`, NumPy `2.5.0`, `mlxtend` (Apriori & `association_rules`), Matplotlib/Seaborn (in notebook)
- **Interactive BI Application:** Streamlit `1.58.0`, Plotly `6.8.0`, custom CSS theme (`assets/style.css`)
- **Legacy / Companion BI Artifact:** Microsoft Power BI (`05_Dashboard/RetailPulse_Dashboard.pbix`)

## 6. System Architecture

```mermaid
flowchart LR
    A["01_Raw_Data (6 Clean CSVs)"] --> B["02_SQL_Scripts (Star Schema DDL & Loaders)"]
    B --> C["03_Transformed_Data (transformed_retail_dataset.csv)"]
    C --> D["04_Basket_Analysis (Apriori Notebook & Rules)"]
    D --> E["05_Dashboard Summary CSVs"]
    C --> F["Streamlit BI App (05_Dashboard/app.py)"]
    E --> F
    A --> F
    D --> F
    F --> G["6 Interactive Modules & CSV Exports"]
```

## 7. Data Flow & Pipeline Reproducibility

### End-to-End Flow

```text
Raw CSV files (01_Raw_Data/)
  → Raw PostgreSQL tables (02_SQL_Scripts/00_create_raw_schema_and_load.sql)
  → Analytics star schema (02_SQL_Scripts/01, 02, 03)
  → Analytics KPI view (02_SQL_Scripts/05_create_analytics_views.sql)
  → Data quality & reconciliation checks (02_SQL_Scripts/04_data_quality_checks.sql)
  → Transformed retail dataset (03_Transformed_Data/transformed_retail_dataset.csv)
  → Basket analysis & summary CSVs (04_Basket_Analysis/RetailPulse_Basket_Analysis.ipynb)
  → Interactive Streamlit BI dashboard (05_Dashboard/app.py)
```

### Automated vs. Manually Executed Steps

| Stage | Artifact / Script | Execution Mode | Notes |
| --- | --- | --- | --- |
| 1. Raw CSV Inputs | `01_Raw_Data/*.csv` (6 files) | Pre-cleaned static input | `transactions` (192), `transaction_items` (620), `products` (12), `stores` (2), `calendar` (672), `promotions` (1) |
| 2. Raw DB Load | `02_SQL_Scripts/00_create_raw_schema_and_load.sql` | **Manual** (`psql` from project root) | Creates `raw.*` with PK/FK/CHECK constraints and ingests CSVs via `\copy` (`NULL ''` handles empty `promo_id`) |
| 3. Star Schema DDL | `02_SQL_Scripts/01_create_analytics_schema.sql` | **Manual** (`psql`) | Creates `analytics.dim_*` and `analytics.fact_sales` |
| 4. Dimension & Fact Load | `02_SQL_Scripts/02_load_dimension_tables.sql`, `03_load_fact_sales.sql` | **Manual** (`psql`, idempotent upserts) | Safe to re-run via `ON CONFLICT ... DO UPDATE` |
| 5. KPI View Creation | `02_SQL_Scripts/05_create_analytics_views.sql` | **Manual** (`psql`) | Defines `analytics.vw_sales_kpis` (completed orders only, zero fan-out) |
| 6. Data Quality Checks | `02_SQL_Scripts/04_data_quality_checks.sql` | **Manual** (`psql`) | Row counts, uniqueness, FK orphans, invalid values, and `SELECT * FROM analytics.vw_sales_kpis;` |
| 7. Transformed CSV Export | `03_Transformed_Data/transformed_retail_dataset.csv` | **Manual** (SQL export / CSV snapshot) | Matches exact inner join of `raw.transaction_items`, `raw.transactions`, and `raw.products.unit_cost_usd` (`620` rows) |
| 8. Basket Analysis & Summary CSVs | `04_Basket_Analysis/RetailPulse_Basket_Analysis.ipynb` | **Manual** (Jupyter run-all, 35 cells) | Computes `mlxtend` Apriori rules (68) and exports 7 summary CSVs into `05_Dashboard/` |
| 9. Dashboard Ingestion & Reconciliation | `05_Dashboard/app.py` (`utils/data_loader.py`) | **Automated** on app launch (`@st.cache_data`) | Validates 13 datasets, harmonizes `basket_size_by_segment` column aliases, reconciles totals against Stage 1 CSVs |
| 10. Filtering, KPIs, Charts & CSV Exports | `05_Dashboard/pages/1..6_*.py` | **Automated** on user interaction | Live recomputation of KPIs, charts, insights, and downloadable CSVs |

### Recommended PostgreSQL Execution Order (from project root)

```powershell
psql -d <your_database> -f 02_SQL_Scripts/00_create_raw_schema_and_load.sql
psql -d <your_database> -f 02_SQL_Scripts/01_create_analytics_schema.sql
psql -d <your_database> -f 02_SQL_Scripts/02_load_dimension_tables.sql
psql -d <your_database> -f 02_SQL_Scripts/03_load_fact_sales.sql
psql -d <your_database> -f 02_SQL_Scripts/05_create_analytics_views.sql
psql -d <your_database> -f 02_SQL_Scripts/04_data_quality_checks.sql
```

## 8. Database Schema (`02_SQL_Scripts/01_create_analytics_schema.sql`)

```mermaid
erDiagram
    dim_product ||--o{ fact_sales : "product_id"
    dim_store ||--o{ fact_sales : "store_id"
    dim_date ||--o{ fact_sales : "ordered_on"
    dim_promotion |o--o{ fact_sales : "promo_id"

    dim_product {
        varchar product_id PK
        varchar category
        numeric unit_cost_usd
        numeric unit_list_price_usd
    }
    dim_store {
        varchar store_id PK
        varchar region
    }
    dim_date {
        date date PK
        int year
        int month
        int week_of_year
    }
    dim_promotion {
        varchar promo_id PK
        date start_on
        date end_on
        text scope
        text description
    }
    fact_sales {
        varchar line_id PK
        varchar order_id
        varchar customer_id
        varchar channel
        varchar segment
        varchar status
        varchar product_id FK
        varchar store_id FK
        date ordered_on FK
        varchar promo_id FK
        int quantity
        numeric unit_price_usd
        numeric unit_cost_usd
        numeric discount_usd
        int returned_qty
        numeric refund_usd
    }
```

> **SQL Completion Note:** `00_create_raw_schema_and_load.sql` now creates and loads all 6 `raw.*` tables, and `05_create_analytics_views.sql` now defines `analytics.vw_sales_kpis` consumed by `04_data_quality_checks.sql`. Execution against a live PostgreSQL server should be run in the order listed in Section 7 (`00` → `01` → `02` → `03` → `05` → `04`).

## 9. Analytical Methodology

### Financial KPI Definitions (Completed Orders Only, USD)
- `Gross Sales = SUM(quantity × unit_price_usd)`
- `Net Sales (Total Revenue) = SUM(quantity × unit_price_usd − discount_usd − refund_usd)`
- `Net COGS = SUM((quantity − returned_qty) × unit_cost_usd)`
- `Gross Profit = Net Sales − Net COGS`
- `Gross Margin (%) = (Gross Profit / Net Sales) × 100`
- `Average Order Value (AOV) = Net Sales / COUNT(DISTINCT order_id)`
- `Units Sold = SUM(quantity)` (gross units ordered on completed orders; `returned_qty` tracked separately)

### Market Basket Methodology
- Scope: `186` completed orders, excluding fully returned line items (`quantity − returned_qty > 0`), matching `RetailPulse_Basket_Analysis.ipynb`.
- **Support (%)** = Orders containing $A \cup B$ ÷ Total completed orders × 100
- **Confidence (%)** = Orders containing $A \cup B$ ÷ Orders containing $A$ × 100
- **Lift (x)** = $P(B \mid A) / P(B)$ (`1.0x` = independence; `>1.0x` = positive association).
- Note: **Association does not imply causation.**

### Promotion & Temporal Methodology
- Promotions are evaluated using confirmed `promo_id` linkage (zero cancelled lines carry `promo_id`; all 8 completed orders inside Nov 1–28, 2025 are tagged `PROMO1`).
- Daily revenue clearly separates **calendar days** (from `calendar_clean.csv`) vs. **active order days** (`186`).
- YoY comparisons render only when ≥2 years with ≥6 active months each are inside the active filter window.

## 10. Dashboard Modules (`05_Dashboard/`)

1. **Executive Overview** (`pages/1_Executive_Overview.py`) — 6 core KPIs + YoY deltas, monthly revenue/profit trajectory, category donut, store & channel comparisons, top products table, data-driven insights.
2. **Product Intelligence** (`pages/2_Product_Analytics.py`) — SKU KPI strip, SKU search/category focus/sorting, complete SKU matrix, Top/Bottom revenue, units, and profit bars, Pareto revenue share curve, product insights.
3. **Category Insights** (`pages/3_Category_Insights.py`) — Category KPI strip, revenue vs. profit bars, share donut, gross margin comparison, category table, tabbed product mix (within-category share, treemap, SKU mix table), category insights.
4. **Market Basket Intelligence** (`pages/4_Market_Basket_Analysis.py`) — Apriori (68 rules) & 1-to-1 pair (132 rules) explorer with Support/Confidence/Lift sliders, search, CSV export, Top 10 Lift/Confidence bars, Support vs. Confidence scatter, Lift histogram, combination table, Cross-Sell SKU selector, and Basket Size Analysis by segment.
5. **Seasonal Intelligence** (`pages/5_Seasonal_Analytics.py`) — Temporal KPIs, combined monthly Revenue/Profit/Orders chart, MoM table + CSV export, Mon→Sun weekday analysis with metric switcher, quarterly revenue/profit bars, category seasonality lines, YoY monthly comparison, and temporal insights.
6. **Promotion Intelligence** (`pages/6_Promotion_Analytics.py`) — Promotion KPIs, `PROMO1` summary table + CSV export, Promo vs. Ordinary Baseline per-order comparison, Gross-to-Profit waterfall bridge, Discount vs. Revenue scatter, discount rate distribution, category promo breakdown, Nov 2024 vs. Nov 2025 table, and evidence-based insights.

## 11. Testing Methodology

- Python bytecode compilation (`py_compile`) across all 18 dashboard Python files.
- Automated data validation across all 13 loaded datasets (schema, duplicates, nulls, coercion, missing-file handling).
- Referential integrity & PK uniqueness checks across all 6 raw tables and `transformed_retail_dataset.csv`.
- Independent mathematical recomputation of all 132 pairwise rules (`basket_analysis_rules.csv`) and all 68 Apriori rules (`python_basket_association_rules.csv`) against kept-only completed orders.
- Exact reconciliation against all 5 Stage 1 summary CSVs and `basket_size_by_segment.csv`.
- Streamlit `AppTest` verification across all 6 pages, global filters, SKU search, rule source switching, cross-sell lookup, weekday metric switcher, empty filter states, and standalone page execution.
- Live headless Streamlit server startup probes verifying `/_stcore/health` (`ok`) and `/` (`HTTP 200`).

## 12. Verified Results

- **Orders & Volume:** `186` completed orders (`6` cancelled excluded), `891` gross units sold (`24` returned, `2.7%` return rate), `8` unique customers, `12` SKUs.
- **Revenue & Profit:** `$17,974.00` gross sales, `$1,010.30` discounts, `$332.90` refunds, `$16,630.80` net revenue, `$7,944.00` net COGS, `$8,686.80` gross profit (`52.23%` gross margin, `$89.41` AOV).
- **Category Leaders:** `Office` (`$6,056.10` rev / `$3,140.10` profit / `51.85%` margin), `Home` (`$5,965.20` / `$3,130.20` / `52.47%`), `Grocery` (`$4,609.50` / `$2,416.50` / `52.42%`).
- **Top SKUs:** Highest revenue `P12` (`$2,062.40`); highest volume `P02` (`122` units); highest margin `P01` (`56.99%`).
- **Basket Rules:** Strongest multi-item Apriori rule `P02, P11 → P01` (`5.38%` support, `62.50%` confidence, `2.98x` lift). Strongest 1-to-1 pair `P01 → P02` (`39` orders, `20.97%` support, `100.00%` confidence, `2.33x` lift). Exact match to kept-only baskets (`0.0000` max error for Apriori CSV; `0.0049` rounding only for 2-decimal pair CSV).
- **Basket Size (Kept SKUs):** `Loyal` = `3.22` avg (`90` orders, range `3–4`); `Regular` = `2.99` avg (`96` orders, range `2–4`).
- **Seasonality & YoY:** Peak month `Jan 2024` (`$799.90`), lowest month `Nov 2025` (`$587.20`), peak weekday `Saturday` (`$2,557.50`). YoY 2025 vs. 2024: revenue `-1.9%`, profit `-2.7%`, orders `0.0%` (`93` vs. `93`), units `+3.0%`.
- **Promotion (`PROMO1`, Nov 1–28, 2025):** `8` orders, `43` units, `$744.00` gross, `$148.80` discount (`20.0%` vs. `5.0%` baseline), `$8.00` refunds, `$587.20` net revenue, `$262.20` gross profit (`44.65%` margin vs. `52.51%` baseline). Nov 2025 vs. Nov 2024: units `+10.3%`, net revenue `-21.6%`, gross profit `-33.2%`.

## 13. Limitations

1. **Synthetic 28-day calendar:** `calendar_clean.csv` contains 28 days for every month (`336` days/year, `672` total; days 29–31 are omitted). Seasonal findings reflect observed variation on this calendar rather than statistically established calendar seasonality.
2. **Missing descriptive names:** `products_clean.csv` contains SKU IDs (`P01`–`P12`) and categories only (no product names); `promotions_clean.csv` contains `PROMO1` and description only (no campaign title).
3. **Single promotion & small sample:** Only one promotional campaign (`8` orders) exists, so promotional comparisons are directional rather than causal estimates of lift.
4. **1:1 dimension overlap:** In this dataset, `S1` (East) maps 100% to `in_store` / `regular`, and `S2` (West) maps 100% to `online` / `loyal`, preventing independent separation of store, channel, and segment effects.
5. **Precomputed basket rules:** The rule explorer reflects the full 186-order precomputed CSVs (global sidebar filters apply to the Basket Size Distribution chart).
6. **Schema naming consistency (handled without overwriting CSVs):** `04_Basket_Analysis/basket_size_by_segment.csv` uses `avg_distinct_products_per_order`/`min_basket_size`/`max_basket_size`, whereas `05_Dashboard/basket_size_by_segment.csv` uses `average_basket_size`/`min_products`/`max_products` (identical numeric values). `utils/data_loader.py` now harmonizes both schemas automatically on read.
7. **Live PostgreSQL execution pending environment:** `psql` / PostgreSQL server is not installed on the local development machine, so `00_create_raw_schema_and_load.sql` and `05_create_analytics_views.sql` have been verified via static SQL/reference checks and SQLite-equivalent logic execution rather than against a live PostgreSQL instance.

## 14. Conclusion

RetailPulse successfully delivers a reconciled, data-verified retail analytics stack spanning star-schema SQL scripts, mathematically verified Apriori market basket analysis, comprehensive documentation, and an interactive 6-module Streamlit + Plotly dashboard. Its analytical transparency—clearly distinguishing association from causation, confirmed redemption from availability, and observed trends from statistical seasonality—makes it a dependable, presentation-ready Business Intelligence platform.
