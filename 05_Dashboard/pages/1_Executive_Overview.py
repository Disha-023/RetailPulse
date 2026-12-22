"""Module 1: Executive Overview dashboard page."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd
import streamlit as st


DASHBOARD_DIR = Path(__file__).resolve().parent.parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.charts import (
    chart_category_donut,
    chart_channel_performance,
    chart_sales_trend,
    chart_store_comparison,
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
from utils.calculations import (
    compute_category_table,
    compute_channel_table,
    compute_kpis,
    compute_monthly_trend,
    compute_product_table,
    compute_store_table,
    compute_yoy_comparison,
)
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


def _delta_tuple(pct: float | None, label_suffix: str, is_pts: bool = False) -> tuple[str | None, str]:
    if pct is None or math.isnan(pct):
        return None, "neutral"
    tone = "positive" if pct > 0.05 else ("negative" if pct < -0.05 else "neutral")
    if is_pts:
        return f"{pct:+.2f} pts {label_suffix}", tone
    return f"{pct:+.1f}% {label_suffix}", tone


def render_page() -> None:
    bundle, df, filter_meta = _get_context()

    pills = [
        ("Status", "Completed Orders"),
        ("Period", filter_meta.get("date_label", "All Dates")),
        ("Currency", "USD ($)"),
    ]
    render_page_header(
        title="Executive Overview",
        subtitle="A consolidated view of retail performance and business health.",
        eyebrow="RETAILPULSE · EXECUTIVE SUMMARY",
        pills=pills,
        show_live_dot=True,
    )

    if filter_meta.get("is_filtered") and filter_meta.get("active_filters"):
        render_note_banner("Active filters — " + "  |  ".join(filter_meta["active_filters"]))

    if df.empty:
        st.info("No completed sales records match the current filter selection. Click **Reset Filters** in the sidebar to restore the full view.")
        return

    # ── KPI Summary ──────────────────────────────────────────────────────────
    kpis = compute_kpis(df)
    yoy = compute_yoy_comparison(df)
    prior_year = yoy["prior_year"]
    yoy_suffix = f"vs {int(prior_year)}" if prior_year is not None else ""

    rev_delta, rev_tone = _delta_tuple(yoy["revenue_pct"], yoy_suffix)
    prof_delta, prof_tone = _delta_tuple(yoy["profit_pct"], yoy_suffix)
    ord_delta, ord_tone = _delta_tuple(yoy["orders_pct"], yoy_suffix)
    unit_delta, unit_tone = _delta_tuple(yoy["units_pct"], yoy_suffix)
    aov_delta, aov_tone = _delta_tuple(yoy["aov_pct"], yoy_suffix)
    mgn_delta, mgn_tone = _delta_tuple(yoy["margin_pts"], yoy_suffix, is_pts=True)

    kpi_items = [
        {
            "label": "Total Revenue",
            "value": format_currency(kpis["net_sales"]),
            "subtitle": f"Net sales after {format_currency(kpis['discounts'] + kpis['refunds'], 0)} disc./refunds",
            "icon": "revenue",
            "delta_text": rev_delta,
            "delta_tone": rev_tone,
        },
        {
            "label": "Total Profit",
            "value": format_currency(kpis["gross_profit"]) if bundle.has_profit_data else "N/A",
            "subtitle": f"COGS: {format_currency(kpis['net_cogs'], 0)}" if bundle.has_profit_data else "Cost data unavailable",
            "icon": "profit",
            "delta_text": prof_delta if bundle.has_profit_data else None,
            "delta_tone": prof_tone,
        },
        {
            "label": "Total Orders",
            "value": format_number(kpis["total_orders"]),
            "subtitle": f"{format_number(kpis['unique_customers'])} unique customers",
            "icon": "orders",
            "delta_text": ord_delta,
            "delta_tone": ord_tone,
        },
        {
            "label": "Units Sold",
            "value": format_number(kpis["units_sold"]),
            "subtitle": f"{format_number(kpis['returned_qty'])} returned ({format_percent(kpis['return_rate_pct'])})",
            "icon": "units",
            "delta_text": unit_delta,
            "delta_tone": unit_tone,
        },
        {
            "label": "Average Order Value",
            "value": format_currency(kpis["aov"]),
            "subtitle": f"Avg {kpis['avg_units_per_order']:.2f} units / order" if not math.isnan(kpis["avg_units_per_order"]) else "",
            "icon": "aov",
            "delta_text": aov_delta,
            "delta_tone": aov_tone,
        },
        {
            "label": "Profit Margin",
            "value": format_percent(kpis["profit_margin_pct"], decimals=2) if bundle.has_profit_data else "N/A",
            "subtitle": "Gross profit ÷ net revenue" if bundle.has_profit_data else "Cost data unavailable",
            "icon": "margin",
            "delta_text": mgn_delta if bundle.has_profit_data else None,
            "delta_tone": mgn_tone,
        },
    ]

    render_kpi_row(kpi_items[:3], columns_per_row=3)
    st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)
    render_kpi_row(kpi_items[3:], columns_per_row=3)

    # Precompute executive tables once
    monthly_df = compute_monthly_trend(df)
    cat_df = compute_category_table(df)
    prod_df = compute_product_table(df)
    store_df = compute_store_table(df)
    chan_df = compute_channel_table(df)

    # ── Row 1: Trend + Category Contribution ─────────────────────────────────
    render_section_header(
        "Revenue & Category Trajectory",
        "Monthly performance trajectory alongside revenue contribution across product categories.",
    )
    col_trend, col_cat = st.columns([1.65, 1.0], gap="medium")

    with col_trend:
        with st.container(border=True):
            render_card_header(
                "Monthly Sales Performance Trend",
                "Net revenue and gross profit across completed orders by month.",
            )
            st.plotly_chart(chart_sales_trend(monthly_df, height=330), width="stretch", config={"displayModeBar": False})

    with col_cat:
        with st.container(border=True):
            render_card_header(
                "Category Revenue Contribution",
                "Share of total net sales by product category.",
            )
            if not cat_df.empty:
                st.plotly_chart(chart_category_donut(cat_df, height=330), width="stretch", config={"displayModeBar": False})
            else:
                st.info("Category data is unavailable for the selected records.")

    # ── Row 2: Store & Channel Performance ───────────────────────────────────
    render_section_header(
        "Store & Channel Performance",
        "Side-by-side comparison of retail locations and sales channels.",
    )
    col_store, col_chan = st.columns([1.1, 1.0], gap="medium")

    with col_store:
        with st.container(border=True):
            render_card_header(
                "Store Performance Comparison",
                "Net revenue and gross profit by store (hover for orders & units).",
            )
            if not store_df.empty:
                st.plotly_chart(chart_store_comparison(store_df, height=285), width="stretch", config={"displayModeBar": False})
                store_summary = store_df[["store", "orders", "units_sold", "net_sales", "aov"]].copy()
                if "gross_profit" in store_df.columns:
                    store_summary["gross_profit"] = store_df["gross_profit"]
                    store_summary["gross_margin_pct"] = store_df["gross_margin_pct"]
                st.dataframe(
                    store_summary,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "store": st.column_config.TextColumn("Store"),
                        "orders": st.column_config.NumberColumn("Orders", format="%d"),
                        "units_sold": st.column_config.NumberColumn("Units", format="%d"),
                        "net_sales": st.column_config.NumberColumn("Revenue", format="$%.2f"),
                        "aov": st.column_config.NumberColumn("AOV", format="$%.2f"),
                        "gross_profit": st.column_config.NumberColumn("Profit", format="$%.2f"),
                        "gross_margin_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                    },
                )
            else:
                st.info("Store breakdown unavailable.")

    with col_chan:
        with st.container(border=True):
            render_card_header(
                "Sales Channel Performance",
                "Revenue share versus order share across active channels.",
            )
            if not chan_df.empty:
                st.plotly_chart(chart_channel_performance(chan_df, height=285), width="stretch", config={"displayModeBar": False})
                chan_summary = chan_df[["channel", "orders", "units_sold", "net_sales", "order_share_pct", "revenue_share_pct"]].copy()
                st.dataframe(
                    chan_summary,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "channel": st.column_config.TextColumn("Channel"),
                        "orders": st.column_config.NumberColumn("Orders", format="%d"),
                        "units_sold": st.column_config.NumberColumn("Units", format="%d"),
                        "net_sales": st.column_config.NumberColumn("Revenue", format="$%.2f"),
                        "order_share_pct": st.column_config.NumberColumn("Order Share", format="%.1f%%"),
                        "revenue_share_pct": st.column_config.NumberColumn("Rev Share", format="%.1f%%"),
                    },
                )
            else:
                st.info("Channel breakdown unavailable.")

    # ── Row 3: Top-Performing Products Table ─────────────────────────────────
    render_section_header(
        "Top-Performing Products",
        "Ranked by net revenue. Click column headers to sort interactively. Source catalog identifies SKUs by ID (no product names).",
    )
    with st.container(border=True):
        top_n_show = min(len(prod_df), 10)
        display_cols = ["rank", "product_id"]
        if "category_label" in prod_df.columns:
            display_cols.append("category_label")
        display_cols.extend(["units_sold", "net_sales", "revenue_share_pct"])
        if "gross_profit" in prod_df.columns:
            display_cols.extend(["gross_profit", "gross_margin_pct"])

        st.dataframe(
            prod_df[display_cols].head(top_n_show),
            width="stretch",
            hide_index=True,
            column_config={
                "rank": st.column_config.NumberColumn("Rank", format="#%d", width="small"),
                "product_id": st.column_config.TextColumn("SKU"),
                "category_label": st.column_config.TextColumn("Category"),
                "units_sold": st.column_config.NumberColumn("Units Sold", format="%d"),
                "net_sales": st.column_config.NumberColumn("Net Revenue", format="$%.2f"),
                "revenue_share_pct": st.column_config.ProgressColumn(
                    "Revenue Share", format="%.1f%%", min_value=0, max_value=100
                ),
                "gross_profit": st.column_config.NumberColumn("Gross Profit", format="$%.2f"),
                "gross_margin_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
            },
        )

    # ── Row 4: Data-Driven Business Insights ─────────────────────────────────
    render_section_header(
        "Key Business Insights",
        "Observations generated strictly from the currently filtered dataset.",
    )
    insights: list[dict[str, str]] = []

    if not cat_df.empty:
        top_cat = cat_df.iloc[0]
        insights.append({
            "tag": "Top Category",
            "headline": f"{top_cat['category_label']} — {format_currency(top_cat['net_sales'])}",
            "body": (
                f"Contributes {format_percent(top_cat['revenue_share_pct'])} of filtered revenue "
                f"across {int(top_cat['units_sold']):,} units sold"
                + (f" at a {format_percent(top_cat['gross_margin_pct'], 2)} gross margin." if "gross_margin_pct" in top_cat else ".")
            ),
            "tone": "default",
        })

    if not prod_df.empty:
        top_prod = prod_df.iloc[0]
        insights.append({
            "tag": "Top-Performing SKU",
            "headline": f"{top_prod['product_id']} — {format_currency(top_prod['net_sales'])}",
            "body": (
                f"Accounts for {format_percent(top_prod['revenue_share_pct'])} of net revenue "
                f"with {int(top_prod['units_sold']):,} units sold"
                + (f" and {format_currency(top_prod['gross_profit'])} gross profit." if "gross_profit" in top_prod else ".")
            ),
            "tone": "positive",
        })

    if not store_df.empty:
        top_store = store_df.iloc[0]
        insights.append({
            "tag": "Leading Store",
            "headline": f"{top_store['store']} — {format_currency(top_store['net_sales'])}",
            "body": (
                f"Drives {format_percent(top_store['revenue_share_pct'])} of revenue from "
                f"{int(top_store['orders']):,} orders (AOV: {format_currency(top_store['aov'])})."
            ),
            "tone": "info",
        })

    if not chan_df.empty:
        top_chan = chan_df.iloc[0]
        body = (
            f"Generates {format_percent(top_chan['revenue_share_pct'])} of revenue from "
            f"{format_percent(top_chan['order_share_pct'])} of orders (AOV: {format_currency(top_chan['aov'])})."
        )
        # Flag real structural overlap transparently when all dimensions are present
        if len(store_df) == 2 and len(chan_df) == 2 and store_df["orders"].tolist() == chan_df["orders"].tolist():
            body += " Note: Store, channel, and customer segment align 1:1 in this dataset."
        insights.append({
            "tag": "Leading Channel",
            "headline": f"{top_chan['channel']} — {format_currency(top_chan['net_sales'])}",
            "body": body,
            "tone": "warning",
        })

    if insights:
        cols = st.columns(len(insights), gap="small")
        for col, item in zip(cols, insights):
            with col:
                render_insight_card(item["tag"], item["headline"], item["body"], item["tone"])

    # Peak & Lowest month footnote when trend has >= 2 months
    if len(monthly_df) >= 2:
        peak_row = monthly_df.loc[monthly_df["net_sales"].idxmax()]
        low_row = monthly_df.loc[monthly_df["net_sales"].idxmin()]
        st.caption(
            f"Monthly range: Peak revenue in **{peak_row['month_label']}** ({format_currency(peak_row['net_sales'])}, "
            f"{int(peak_row['orders'])} orders) · Lowest in **{low_row['month_label']}** ({format_currency(low_row['net_sales'])}, "
            f"{int(low_row['orders'])} orders)."
        )


render_page()
