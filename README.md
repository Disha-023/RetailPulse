# RetailPulse — Product Mix and Basket Analytics Engine

**Product Intelligence. Smarter Retail Decisions.**

An end-to-end retail Business Intelligence project combining **SQL star-schema warehousing**, **Python/Apriori market basket analysis**, and an interactive **6-module Streamlit + Plotly dashboard** (plus an original Power BI report).

---

## Project Structure

```text
RetailPulse_Product_Mix_and_Basket_Analytics/
├── 01_Raw_Data/               # Cleaned source CSV tables (transactions, items, products, stores, calendar, promotions)
├── 02_SQL_Scripts/            # PostgreSQL raw loader (00), star schema (01-03), KPI view (05), DQ checks (04)
├── 03_Transformed_Data/       # Joined line-level sales dataset (transformed_retail_dataset.csv)
├── 04_Basket_Analysis/        # Executed Apriori notebook, Word report, pairwise rules & segment basket CSVs
├── 05_Dashboard/              # Interactive Streamlit BI app (6 modules), summary CSVs & RetailPulse_Dashboard.pbix
├── 06_Documentation/          # Complete project documentation (architecture, pipeline, methodology, limitations)
└── pyrightconfig.json         # IDE import-root configuration for 05_Dashboard/
```

### SQL Pipeline Execution Order (PostgreSQL `psql`, from project root)

```text
00_create_raw_schema_and_load.sql → 01_create_analytics_schema.sql → 02_load_dimension_tables.sql
→ 03_load_fact_sales.sql → 05_create_analytics_views.sql → 04_data_quality_checks.sql
```

---

## Key Verified Metrics (Completed Orders, USD)

| Metric | Value |
| --- | --- |
| Completed Orders | `186` (`6` cancelled orders excluded) |
| Gross Units Ordered | `891` (`24` returned units / `2.7%` return rate) |
| Gross Sales | `$17,974.00` |
| Net Revenue (Net Sales) | `$16,630.80` |
| Net COGS | `$7,944.00` |
| Gross Profit | `$8,686.80` (`52.23%` gross margin) |
| Average Order Value | `$89.41` |
| Strongest Apriori Rule | `P02, P11 → P01` (`5.38%` support, `62.50%` confidence, `2.98x` lift) |
| Strongest 1-to-1 Pair | `P01 → P02` (`39` orders, `20.97%` support, `100.00%` confidence, `2.33x` lift) |
| Promotion (`PROMO1`, Nov 2025) | `8` orders, `$587.20` net revenue, `$262.20` profit (`44.65%` margin at `20.0%` disc.) |

---

## Quick Start — Launch the Dashboard

Install dependencies (if not already installed):

```powershell
python -m pip install -r 05_Dashboard/requirements.txt
```

Launch the Streamlit dashboard from the project root:

```powershell
python -m streamlit run 05_Dashboard/app.py
```

Or from inside `05_Dashboard/`:

```powershell
python -m streamlit run app.py
```

## Documentation

- Full project documentation: [06_Documentation/RetailPulse_Project_Documentation.md](06_Documentation/RetailPulse_Project_Documentation.md)
- Dashboard README: [05_Dashboard/README.md](05_Dashboard/README.md)
- Basket Analysis Report: `04_Basket_Analysis/RetailPulse_Basket_Analysis_Report.docx`
