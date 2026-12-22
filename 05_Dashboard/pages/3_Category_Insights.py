"""Module 3: Category Insights (Category Intelligence) dashboard page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


DASHBOARD_DIR = Path(__file__).resolve().parent.parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.charts import (
    chart_category_donut,
    chart_category_margin,
    chart_category_product_mix,
    chart_category_rev_profit,
    chart_category_stacked_mix,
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
from utils.calculations import compute_category_product_mix, compute_category_table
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
        title="Category Intelligence",
        subtitle="Analyse category-level sales, profitability and product mix.",
        eyebrow="RETAILPULSE · CATEGORY INSIGHTS",
        pills=[
            ("Status", "Completed Orders"),
            ("Period", filter_meta.get("date_label", "All Dates")),
            ("Currency", "USD ($)"),
        ],
    )

    if filter_meta.get("is_filtered") and filter_meta.get("active_filters"):
        render_note_banner("Active filters — " + "  |  ".join(filter_meta["active_filters"]))

    if df.empty:
        st.info("No completed sales records match the current filter selection. Click **Reset Filters** in the sidebar to restore the full view.")
        return

    if not bundle.has_category_data:
        st.error("Category dimension is unavailable because `products_clean.csv` could not be loaded or lacks a `category` column.")
        return

    cat_df = compute_category_table(df)
    mix_df = compute_category_product_mix(df)

    if cat_df.empty:
        st.info("No category summary data available for the active selection.")
        return

    # ── Category KPI Summary ─────────────────────────────────────────────────
    top_rev_cat = cat_df.loc[cat_df["net_sales"].idxmax()]
    avg_cat_rev = float(cat_df["net_sales"].mean())

    kpi_items = [
        {
            "label": "Total Categories",
            "value": format_number(len(cat_df)),
            "subtitle": f"{int(cat_df['product_count'].sum())} active SKUs total",
            "icon": "category",
        },
        {
            "label": "Highest Revenue Category",
            "value": str(top_rev_cat["category_label"]),
            "subtitle": f"{format_currency(top_rev_cat['net_sales'])} ({format_percent(top_rev_cat['revenue_share_pct'])})",
            "icon": "award",
        },
    ]

    if bundle.has_profit_data and "gross_profit" in cat_df.columns:
        top_prof_cat = cat_df.loc[cat_df["gross_profit"].idxmax()]
        kpi_items.append({
            "label": "Highest Profit Category",
            "value": str(top_prof_cat["category_label"]),
            "subtitle": f"{format_currency(top_prof_cat['gross_profit'])} ({format_percent(top_prof_cat['gross_margin_pct'], 2)} margin)",
            "icon": "profit",
        })
    else:
        kpi_items.append({
            "label": "Highest Profit Category",
            "value": "N/A",
            "subtitle": "Cost/profit data unavailable",
            "icon": "profit",
        })

    kpi_items.append({
        "label": "Avg Category Revenue",
        "value": format_currency(avg_cat_rev),
        "subtitle": "Mean net sales per category",
        "icon": "revenue",
    })

    render_kpi_row(kpi_items, columns_per_row=4)

    # ── Revenue vs Profit & Category Contribution ────────────────────────────
    render_section_header(
        "Category Revenue & Contribution",
        "Compare sales scale, profit generation, and overall revenue share across categories.",
    )
    col_rev, col_share = st.columns([1.4, 1.0], gap="medium")

    with col_rev:
        with st.container(border=True):
            render_card_header(
                "Category Revenue vs. Gross Profit",
                "Side-by-side dollar performance across active product categories.",
            )
            st.plotly_chart(
                chart_category_rev_profit(cat_df, height=330),
                width="stretch",
                config={"displayModeBar": False},
            )

    with col_share:
        with st.container(border=True):
            render_card_header(
                "Category Sales Share",
                "Percentage contribution to total filtered net revenue.",
            )
            st.plotly_chart(
                chart_category_donut(cat_df, height=330),
                width="stretch",
                config={"displayModeBar": False},
            )

    # ── Profitability & Margin View ──────────────────────────────────────────
    if bundle.has_profit_data and "gross_margin_pct" in cat_df.columns:
        render_section_header(
            "Category Profitability",
            "Margin efficiency comparison alongside dollar profit contribution.",
        )
        col_mgn, col_table = st.columns([1.0, 1.35], gap="medium")

        with col_mgn:
            with st.container(border=True):
                render_card_header(
                    "Gross Margin by Category (%)",
                    "Net profitability efficiency relative to revenue.",
                )
                st.plotly_chart(
                    chart_category_margin(cat_df, height=280),
                    width="stretch",
                    config={"displayModeBar": False},
                )

        with col_table:
            with st.container(border=True):
                render_card_header(
                    "Category Performance Table",
                    "Complete financial and volume breakdown per category.",
                )
                table_cols = [
                    "category_label",
                    "product_count",
                    "units_sold",
                    "net_sales",
                    "revenue_share_pct",
                    "gross_profit",
                    "gross_margin_pct",
                    "return_rate_pct",
                ]
                st.dataframe(
                    cat_df[table_cols],
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "category_label": st.column_config.TextColumn("Category"),
                        "product_count": st.column_config.NumberColumn("SKUs", format="%d"),
                        "units_sold": st.column_config.NumberColumn("Units Sold", format="%d"),
                        "net_sales": st.column_config.NumberColumn("Net Revenue", format="$%.2f"),
                        "revenue_share_pct": st.column_config.ProgressColumn(
                            "Rev Share", format="%.1f%%", min_value=0, max_value=100
                        ),
                        "gross_profit": st.column_config.NumberColumn("Gross Profit", format="$%.2f"),
                        "gross_margin_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                        "return_rate_pct": st.column_config.NumberColumn("Return Rate", format="%.1f%%"),
                    },
                )
    else:
        render_section_header("Category Performance Table")
        with st.container(border=True):
            st.dataframe(
                cat_df[["category_label", "product_count", "units_sold", "net_sales", "revenue_share_pct"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "category_label": st.column_config.TextColumn("Category"),
                    "product_count": st.column_config.NumberColumn("SKUs", format="%d"),
                    "units_sold": st.column_config.NumberColumn("Units Sold", format="%d"),
                    "net_sales": st.column_config.NumberColumn("Net Revenue", format="$%.2f"),
                    "revenue_share_pct": st.column_config.ProgressColumn(
                        "Rev Share", format="%.1f%%", min_value=0, max_value=100
                    ),
                },
            )

    # ── Category Product Mix ─────────────────────────────────────────────────
    render_section_header(
        "Category Product Mix",
        "Inspect which SKUs drive the largest share of revenue inside each category.",
    )
    with st.container(border=True):
        tab_stack, tab_tree, tab_mix_tbl = st.tabs(["Within-Category Share", "Revenue Treemap", "SKU Mix Table"])
        with tab_stack:
            st.plotly_chart(
                chart_category_stacked_mix(mix_df, height=340),
                width="stretch",
                config={"displayModeBar": False},
            )
        with tab_tree:
            st.plotly_chart(
                chart_category_product_mix(mix_df, height=380),
                width="stretch",
                config={"displayModeBar": False},
            )
        with tab_mix_tbl:
            mix_cols = ["category_label", "product_id", "units_sold", "net_sales", "share_within_category_pct"]
            if "gross_profit" in mix_df.columns:
                mix_cols.extend(["gross_profit", "gross_margin_pct"])
            st.dataframe(
                mix_df[mix_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "category_label": st.column_config.TextColumn("Category"),
                    "product_id": st.column_config.TextColumn("SKU"),
                    "units_sold": st.column_config.NumberColumn("Units Sold", format="%d"),
                    "net_sales": st.column_config.NumberColumn("Net Revenue", format="$%.2f"),
                    "share_within_category_pct": st.column_config.ProgressColumn(
                        "Share in Category", format="%.1f%%", min_value=0, max_value=100
                    ),
                    "gross_profit": st.column_config.NumberColumn("Gross Profit", format="$%.2f"),
                    "gross_margin_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                },
            )

    # ── Data-Driven Category Insights ────────────────────────────────────────
    render_section_header(
        "Category Insights",
        "Observations calculated dynamically from the active filtered records.",
    )
    top_qty_cat = cat_df.loc[cat_df["units_sold"].idxmax()]
    ins_items: list[dict[str, str]] = [
        {
            "tag": "Revenue Leader",
            "headline": f"{top_rev_cat['category_label']} — {format_currency(top_rev_cat['net_sales'])}",
            "body": (
                f"Accounts for {format_percent(top_rev_cat['revenue_share_pct'])} of total sales "
                f"with an average of {format_currency(top_rev_cat['avg_revenue_per_sku'])} per SKU."
            ),
            "tone": "default",
        },
        {
            "tag": "Volume Leader",
            "headline": f"{top_qty_cat['category_label']} ({int(top_qty_cat['units_sold']):,} units)",
            "body": (
                f"Moves the highest unit volume across {int(top_qty_cat['product_count'])} SKU(s) "
                f"with a {format_percent(top_qty_cat['return_rate_pct'])} return rate."
            ),
            "tone": "info",
        },
    ]

    if bundle.has_profit_data and "gross_margin_pct" in cat_df.columns:
        best_mgn_cat = cat_df.loc[cat_df["gross_margin_pct"].idxmax()]
        ins_items.append({
            "tag": "Margin Leader",
            "headline": f"{best_mgn_cat['category_label']} ({format_percent(best_mgn_cat['gross_margin_pct'], 2)})",
            "body": (
                f"Achieves the highest gross margin rate, delivering "
                f"{format_currency(best_mgn_cat['gross_profit'])} profit on {format_currency(best_mgn_cat['net_sales'])} net sales."
            ),
            "tone": "positive",
        })

    if not mix_df.empty:
        # SKU with the highest share within its own category
        top_anchor = mix_df.loc[mix_df["share_within_category_pct"].idxmax()]
        ins_items.append({
            "tag": "Strongest Category Anchor",
            "headline": f"{top_anchor['product_id']} in {top_anchor['category_label']}",
            "body": (
                f"Alone contributes {format_percent(top_anchor['share_within_category_pct'])} of "
                f"{top_anchor['category_label']} revenue ({format_currency(top_anchor['net_sales'])})."
            ),
            "tone": "warning",
        })

    cols = st.columns(len(ins_items), gap="small")
    for col, item in zip(cols, ins_items):
        with col:
            render_insight_card(item["tag"], item["headline"], item["body"], item["tone"])


render_page()
