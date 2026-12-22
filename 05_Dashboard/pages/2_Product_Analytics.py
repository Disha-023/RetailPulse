"""Module 2: Product Analytics (Product Intelligence) dashboard page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


DASHBOARD_DIR = Path(__file__).resolve().parent.parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.charts import (
    EMERALD,
    PRIMARY,
    ROSE,
    SECONDARY,
    chart_horizontal_sku_bar,
    chart_product_pareto,
)
from components.kpi_cards import render_kpi_row
from components.sidebar import render_sidebar_controls
from components.theme import (
    apply_global_theme,
    render_card_header,
    render_insight_card,
    render_note_banner,
    render_page_header,
    render_section_header,
)
from utils.calculations import compute_product_table
from utils.data_loader import DataBundle, load_retailpulse_data
from utils.formatting import format_currency, format_number, format_percent


def _get_context() -> tuple[DataBundle, pd.DataFrame, dict]:
    ctx = st.session_state.get("_rp_context")
    if ctx is not None:
        return ctx["bundle"], ctx["filtered_df"], ctx["filter_meta"]
    apply_global_theme()
    bundle = load_retailpulse_data()
    filtered_df, filter_meta = render_sidebar_controls(bundle)
    return bundle, filtered_df, filter_meta


def render_page() -> None:
    bundle, df, filter_meta = _get_context()

    render_page_header(
        title="Product Intelligence",
        subtitle="Understand SKU performance, product demand and revenue contribution.",
        eyebrow="RETAILPULSE · PRODUCT ANALYTICS",
        pills=[
            ("Catalog", "ID-based SKUs"),
            ("Period", filter_meta.get("date_label", "All Dates")),
            ("Currency", "USD ($)"),
        ],
    )

    if filter_meta.get("is_filtered") and filter_meta.get("active_filters"):
        render_note_banner("Global filters applied — " + "  |  ".join(filter_meta["active_filters"]))

    if df.empty:
        st.info("No completed sales records match the current filter selection. Click **Reset Filters** in the sidebar to restore the full view.")
        return

    prod_df = compute_product_table(df)
    if prod_df.empty:
        st.warning("Product-level data could not be aggregated from the available columns.")
        return

    # ── In-Page Product Search & Quick Sort Controls ─────────────────────────
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([1.4, 1.1, 1.0, 0.7], gap="small")
        with c1:
            sku_raw = st.text_input(
                "Search SKU",
                placeholder="Type SKU ID (e.g., P12, P06)...",
                key="rp_prod_sku_search",
            )
            sku_search = (sku_raw or "").strip().upper()
        with c2:
            cat_options = ["All Categories"] + sorted(prod_df["category_label"].dropna().unique().tolist()) if "category_label" in prod_df.columns else ["All Categories"]
            local_cat = st.selectbox(
                "Category Focus",
                options=cat_options,
                key="rp_prod_cat_focus",
            ) or "All Categories"
        with c3:
            sort_map = {
                "Net Revenue": "net_sales",
                "Units Sold": "units_sold",
                "Revenue Share (%)": "revenue_share_pct",
                "Avg Selling Price": "avg_selling_price",
                "Return Rate (%)": "return_rate_pct",
            }
            if "gross_profit" in prod_df.columns:
                sort_map["Gross Profit"] = "gross_profit"
                sort_map["Gross Margin (%)"] = "gross_margin_pct"
            sort_label = st.selectbox("Sort Table By", options=list(sort_map.keys()), key="rp_prod_sort_by") or "Net Revenue"
        with c4:
            sort_order = st.selectbox("Order", options=["Descending", "Ascending"], key="rp_prod_sort_order") or "Descending"

    view_df = prod_df.copy()
    if sku_search:
        view_df = view_df[view_df["product_id"].astype(str).str.upper().str.contains(sku_search, na=False)]
    if local_cat != "All Categories" and "category_label" in view_df.columns:
        view_df = view_df[view_df["category_label"] == local_cat]

    if view_df.empty:
        st.info("No SKUs match your current search or category focus.")
        return

    # Sort active view using selected metric (revenue_share_pct stays relative to global filtered total)
    sort_col = sort_map.get(sort_label, "net_sales")
    view_df = view_df.sort_values(sort_col, ascending=(sort_order == "Ascending")).reset_index(drop=True)

    # ── KPI Strip ────────────────────────────────────────────────────────────
    best_rev = prod_df.loc[prod_df["net_sales"].idxmax()]
    best_qty = prod_df.loc[prod_df["units_sold"].idxmax()]
    avg_sku_rev = float(view_df["net_sales"].mean())

    kpi_items = [
        {
            "label": "Active SKUs",
            "value": format_number(len(view_df)),
            "subtitle": f"Out of {len(prod_df)} in filtered sales",
            "icon": "sku",
        },
        {
            "label": "Highest Revenue SKU",
            "value": str(best_rev["product_id"]),
            "subtitle": f"{format_currency(best_rev['net_sales'])} ({format_percent(best_rev['revenue_share_pct'])})",
            "icon": "award",
        },
        {
            "label": "Best-Selling SKU",
            "value": str(best_qty["product_id"]),
            "subtitle": f"{format_number(best_qty['units_sold'])} units sold",
            "icon": "units",
        },
        {
            "label": "Avg Revenue / SKU",
            "value": format_currency(avg_sku_rev),
            "subtitle": "Mean across visible SKUs",
            "icon": "revenue",
        },
    ]
    render_kpi_row(kpi_items, columns_per_row=4)

    # ── Comprehensive Product Performance Table ──────────────────────────────
    render_section_header(
        "Product Performance Matrix",
        "Complete SKU breakdown. Note: Source catalog provides SKU IDs (P01–P12) without descriptive product names.",
    )
    with st.container(border=True):
        cols_to_show = ["product_id"]
        if "category_label" in view_df.columns:
            cols_to_show.append("category_label")
        cols_to_show.extend(["orders", "units_sold", "returned_qty", "net_sales"])
        if "gross_profit" in view_df.columns:
            cols_to_show.extend(["gross_profit", "gross_margin_pct"])
        cols_to_show.extend(["avg_selling_price", "revenue_share_pct", "return_rate_pct"])

        st.dataframe(
            view_df[cols_to_show],
            width="stretch",
            hide_index=True,
            column_config={
                "product_id": st.column_config.TextColumn("SKU"),
                "category_label": st.column_config.TextColumn("Category"),
                "orders": st.column_config.NumberColumn("Orders", format="%d"),
                "units_sold": st.column_config.NumberColumn("Units Sold", format="%d"),
                "returned_qty": st.column_config.NumberColumn("Returned", format="%d"),
                "net_sales": st.column_config.NumberColumn("Net Revenue", format="$%.2f"),
                "gross_profit": st.column_config.NumberColumn("Gross Profit", format="$%.2f"),
                "gross_margin_pct": st.column_config.NumberColumn("Profit Margin", format="%.2f%%"),
                "avg_selling_price": st.column_config.NumberColumn("Avg Selling Price", format="$%.2f"),
                "revenue_share_pct": st.column_config.ProgressColumn(
                    "Revenue Share", format="%.1f%%", min_value=0, max_value=100
                ),
                "return_rate_pct": st.column_config.NumberColumn("Return Rate", format="%.1f%%"),
            },
        )

    # ── Top & Bottom Products by Revenue ─────────────────────────────────────
    n_avail = len(view_df)
    top_k = min(10, n_avail)
    render_section_header(
        "Top & Bottom Products",
        f"Horizontal ranking comparisons across the {n_avail} visible SKU(s).",
    )
    if n_avail <= 10 and n_avail > 1:
        st.caption(
            f"Note: The active dataset contains {n_avail} SKUs total, so Top {top_k} and Bottom {top_k} charts overlap."
        )

    col_top_rev, col_bot_rev = st.columns(2, gap="medium")
    with col_top_rev:
        with st.container(border=True):
            render_card_header(
                f"Top {top_k} Products by Revenue",
                "Highest net revenue-generating SKUs.",
            )
            st.plotly_chart(
                chart_horizontal_sku_bar(
                    view_df,
                    metric_col="net_sales",
                    metric_label="Net Revenue (USD)",
                    is_currency=True,
                    bar_color=PRIMARY,
                    height=max(260, top_k * 28 + 60),
                    top_n=top_k,
                    ascending=False,
                ),
                width="stretch",
                config={"displayModeBar": False},
            )

    with col_bot_rev:
        with st.container(border=True):
            render_card_header(
                f"Bottom {top_k} Products by Revenue",
                "Lowest net revenue-generating SKUs (candidates for bundling or review).",
            )
            st.plotly_chart(
                chart_horizontal_sku_bar(
                    view_df,
                    metric_col="net_sales",
                    metric_label="Net Revenue (USD)",
                    is_currency=True,
                    bar_color=ROSE,
                    height=max(260, top_k * 28 + 60),
                    top_n=top_k,
                    ascending=True,
                ),
                width="stretch",
                config={"displayModeBar": False},
            )

    # ── Quantity Sold & Profit Rankings ──────────────────────────────────────
    col_qty, col_prof = st.columns(2, gap="medium")
    with col_qty:
        with st.container(border=True):
            render_card_header(
                f"Top {top_k} Products by Units Sold",
                "Demand leaders ranked by gross units ordered on completed orders.",
            )
            st.plotly_chart(
                chart_horizontal_sku_bar(
                    view_df,
                    metric_col="units_sold",
                    metric_label="Units Sold",
                    is_currency=False,
                    bar_color=SECONDARY,
                    height=max(260, top_k * 28 + 60),
                    top_n=top_k,
                    ascending=False,
                ),
                width="stretch",
                config={"displayModeBar": False},
            )

    with col_prof:
        with st.container(border=True):
            render_card_header(
                f"Top {top_k} Products by Gross Profit",
                "Profitability leaders ranked by net revenue minus net COGS.",
            )
            if bundle.has_profit_data and "gross_profit" in view_df.columns:
                st.plotly_chart(
                    chart_horizontal_sku_bar(
                        view_df,
                        metric_col="gross_profit",
                        metric_label="Gross Profit (USD)",
                        is_currency=True,
                        bar_color=EMERALD,
                        height=max(260, top_k * 28 + 60),
                        top_n=top_k,
                        ascending=False,
                    ),
                    width="stretch",
                    config={"displayModeBar": False},
                )
            else:
                st.info("Unit cost / profit data is unavailable.")

    # ── Product Revenue Contribution (Pareto) ────────────────────────────────
    render_section_header(
        "Product Revenue Contribution",
        "Individual SKU share of revenue (colored by category) and cumulative contribution curve.",
    )
    with st.container(border=True):
        st.plotly_chart(
            chart_product_pareto(view_df, height=360),
            width="stretch",
            config={"displayModeBar": False},
        )

    # ── Data-Driven Product Insights ─────────────────────────────────────────
    render_section_header(
        "Product Performance Insights",
        "Key findings derived directly from the active filtered SKU set.",
    )
    by_rev = view_df.sort_values("net_sales", ascending=False)
    by_qty = view_df.sort_values("units_sold", ascending=False)
    top_r = by_rev.iloc[0]
    low_r = by_rev.iloc[-1]
    top_q = by_qty.iloc[0]

    top3_n = min(3, len(by_rev))
    top3_share = float(by_rev.head(top3_n)["revenue_share_pct"].sum())
    top3_ids = ", ".join(by_rev.head(top3_n)["product_id"].astype(str).tolist())

    ins_cols = st.columns(4, gap="small")
    with ins_cols[0]:
        render_insight_card(
            "Best-Selling SKU",
            f"{top_q['product_id']} ({int(top_q['units_sold']):,} units)",
            f"Leads volume demand with avg selling price of {format_currency(top_q['avg_selling_price'])}.",
            tone="info",
        )
    with ins_cols[1]:
        render_insight_card(
            "Highest Revenue SKU",
            f"{top_r['product_id']} ({format_currency(top_r['net_sales'])})",
            f"Generates {format_percent(top_r['revenue_share_pct'])} of filtered revenue"
            + (f" at {format_percent(top_r['gross_margin_pct'], 2)} margin." if "gross_margin_pct" in top_r else "."),
            tone="positive",
        )
    with ins_cols[2]:
        render_insight_card(
            "Lowest Revenue SKU",
            f"{low_r['product_id']} ({format_currency(low_r['net_sales'])})",
            f"Contributes {format_percent(low_r['revenue_share_pct'])} of revenue with {int(low_r['returned_qty']):,} returned unit(s) ({format_percent(low_r['return_rate_pct'])} return rate).",
            tone="warning",
        )
    with ins_cols[3]:
        render_insight_card(
            f"Top {top3_n} Revenue Share",
            f"{format_percent(top3_share)} of total",
            f"SKUs {top3_ids} collectively drive {format_currency(by_rev.head(top3_n)['net_sales'].sum())} in net revenue.",
            tone="default",
        )


render_page()
