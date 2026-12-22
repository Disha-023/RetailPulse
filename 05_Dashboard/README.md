# RetailPulse Dashboard

**Product Intelligence. Smarter Retail Decisions.**

A complete 6-module interactive Business Intelligence dashboard built with **Python, Streamlit, Pandas, Plotly, and NumPy** directly inside the existing RetailPulse project workspace. All existing datasets, SQL scripts, Jupyter notebooks, and the Power BI file remain untouched.

## Implemented Modules

### Core Performance
1. **Executive Overview** (`pages/1_Executive_Overview.py`) — Executive KPI grid (Revenue, Profit, Orders, Units Sold, AOV, Margin + YoY deltas), monthly trend, category share donut, store & channel comparisons, ranked top products, and business insights.
2. **Product Intelligence** (`pages/2_Product_Analytics.py`) — SKU KPI summary, search/category focus/sorting, complete SKU matrix, Top/Bottom revenue & volume/profit charts, Pareto contribution curve, and SKU insights.
3. **Category Insights** (`pages/3_Category_Insights.py`) — Category KPI summary, revenue vs. profit comparison, share donut, gross margin comparison, performance table, tabbed product mix (within-category share, treemap, SKU mix table), and category insights.

### Advanced Intelligence
4. **Market Basket Intelligence** (`pages/4_Market_Basket_Analysis.py`) — Precomputed Apriori (`python_basket_association_rules.csv`, 68 rules) and 1-to-1 pair (`basket_analysis_rules.csv`, 132 rules) explorer with Support/Confidence/Lift sliders, SKU/category search, CSV download, 4 Plotly charts (Top 10 Lift, Top 10 Confidence, Support vs. Confidence scatter, Lift distribution), Product Combination pairs table, Cross-Sell Recommendation engine, and Basket Size Analysis by segment (`basket_size_by_segment.csv`).
5. **Seasonal Intelligence** (`pages/5_Seasonal_Analytics.py`) — Temporal KPIs (period sales, best month, best weekday, avg daily revenue across 28-day calendar months, best quarter), combined monthly revenue/profit/orders trend + MoM table & CSV download, weekday performance (Mon→Sun), quarterly summary, category monthly demand profile, YoY comparison, and temporal insights.
6. **Promotion Intelligence** (`pages/6_Promotion_Analytics.py`) — Promotion KPIs (`promotions_clean.csv` joined on confirmed `promo_id`), summary table & CSV download, Promo vs. Ordinary Baseline comparison, Gross-to-Profit waterfall bridge, Discount vs. Revenue scatter, Discount rate distribution, category-wise promo performance, Nov 2024 vs. Nov 2025 comparison, and evidence-based insights.

## Reused Datasets (No Duplication)

- `../03_Transformed_Data/transformed_retail_dataset.csv` — Primary fact table (620 lines; 186 completed orders, 6 cancelled orders excluded).
- `../01_Raw_Data/products_clean.csv`, `stores_clean.csv`, `calendar_clean.csv`, `promotions_clean.csv`
- `../04_Basket_Analysis/basket_analysis_rules.csv` — 132 directed 1-to-1 SKU pair rules with `pair_count`.
- `./product_performance.csv`, `./category_performance.csv`, `./monthly_sales_trend.csv`, `./store_performance.csv`, `./channel_performance.csv`, `./python_basket_association_rules.csv`, `./basket_size_by_segment.csv`.

## Data Conventions & Limitations

- **Currency**: USD (`$`) matching all `*_usd` columns in source datasets.
- **Product & Promotion Names**: Source tables provide SKU IDs (`P01`–`P12`) + categories and `PROMO1` description (no product names or campaign titles).
- **Basket Size Definition**: `basket_size_by_segment.csv` counts distinct *kept (unreturned)* SKUs per completed order (`loyal`: 3.22, `regular`: 2.99).
- **Calendar**: `calendar_clean.csv` contains uniform 28-day months (336 days/year, 672 days total across 2024–2025).
- **Promotions**: 1 campaign (`PROMO1`, Nov 1–28, 2025, 20% discount vs. 5% ordinary baseline); all 8 orders in that window show confirmed `promo_id` redemption.
- **Association vs. Causation**: Rules reflect observed co-occurrence, not causal purchase effects.

## Launch Commands

From the project root:

```powershell
python -m streamlit run 05_Dashboard/app.py
```

Or from inside `05_Dashboard/`:

```powershell
python -m streamlit run app.py
```
