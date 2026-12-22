"""Module 6: Promotion Effectiveness Analytics (Promotion Intelligence) page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


DASHBOARD_DIR = Path(__file__).resolve().parent.parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.kpi_cards import render_kpi_row
from components.sidebar import render_sidebar_controls
from components.stage2_charts import (
    chart_discount_distribution,
    chart_discount_vs_revenue,
    chart_promo_category_breakdown,
    chart_promo_vs_baseline,
    chart_promo_waterfall,
)
from components.theme import (
    apply_global_theme,
    render_card_header,
    render_insight_card,
    render_note_banner,
    render_page_header,
    render_section_header,
)
from utils.data_loader import DataBundle, load_retailpulse_data
from utils.formatting import format_currency, format_number, format_percent
from utils.stage2_calculations import (
    compute_promo_flag_df,
    compute_promo_group_comparison,
    compute_promo_summary_table,
)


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
        title="Promotion Intelligence",
        subtitle="Measure promotional performance and understand discount effectiveness.",
        eyebrow="RETAILPULSE · PROMOTION ANALYTICS",
        pills=[
            ("Linkage", "Confirmed promo_id"),
            ("Period", filter_meta.get("date_label", "All Dates")),
            ("Currency", "USD ($)"),
        ],
    )

    if filter_meta.get("is_filtered") and filter_meta.get("active_filters"):
        render_note_banner("Active filters — " + "  |  ".join(filter_meta["active_filters"]))

    if df.empty:
        st.info("No completed sales records match the current filter selection. Click **Reset Filters** in the sidebar to restore the full view.")
        return

    promo_df = compute_promo_flag_df(df)
    promo_lines = promo_df[promo_df["is_promo"]].copy()
    baseline_lines = promo_df[~promo_df["is_promo"]].copy()
    promo_summary = compute_promo_summary_table(promo_df, bundle.promotions)
    cmp_df = compute_promo_group_comparison(promo_df)

    # ── KPI Cards ────────────────────────────────────────────────────────────
    total_promos = len(bundle.promotions)
    promo_sales = float(promo_lines["net_sales"].sum()) if not promo_lines.empty else 0.0
    promo_orders = int(promo_lines["order_id"].nunique()) if not promo_lines.empty else 0
    promo_gross = float(promo_lines["gross_sales"].sum()) if not promo_lines.empty else 0.0
    promo_disc = float(promo_lines["discount_usd"].sum()) if not promo_lines.empty else 0.0
    avg_promo_disc_pct = (promo_disc / promo_gross * 100.0) if promo_gross > 0 else float("nan")
    window_rev = float(promo_summary["window_net_sales"].sum()) if not promo_summary.empty else 0.0

    kpi_items = [
        {
            "label": "Total Promotions",
            "value": format_number(total_promos),
            "subtitle": "Defined in promotions_clean.csv",
            "icon": "promo",
        },
        {
            "label": "Promotional Sales",
            "value": format_currency(promo_sales),
            "subtitle": "Confirmed promo_id redemptions",
            "icon": "revenue",
        },
        {
            "label": "Avg Promo Discount",
            "value": format_percent(avg_promo_disc_pct, 1) if not promo_lines.empty else "N/A",
            "subtitle": "vs. 5.0% ordinary baseline" if not baseline_lines.empty else "Of gross line sales",
            "icon": "margin",
        },
        {
            "label": "Promo-Linked Orders",
            "value": format_number(promo_orders),
            "subtitle": f"{int(promo_lines['quantity'].sum()) if not promo_lines.empty else 0} units sold",
            "icon": "orders",
        },
        {
            "label": "Window Revenue",
            "value": format_currency(window_rev),
            "subtitle": "All completed sales in promo dates",
            "icon": "calendar",
        },
    ]
    render_kpi_row(kpi_items, columns_per_row=5)

    # ── Promotion Performance Table ──────────────────────────────────────────
    render_section_header(
        "Promotion Performance Summary",
        "Catalog metadata from `promotions_clean.csv` reconciled with actual `promo_id` redemptions on completed orders (no descriptive promo names exist in source data).",
    )
    if not promo_summary.empty:
        with st.container(border=True):
            show_cols = [
                "promo_id",
                "period",
                "scope",
                "description",
                "linked_orders",
                "window_orders",
                "units_sold",
                "avg_discount_pct",
                "net_sales",
                "gross_profit",
                "gross_margin_pct",
            ]
            st.dataframe(
                promo_summary[show_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "promo_id": st.column_config.TextColumn("Promo ID"),
                    "period": st.column_config.TextColumn("Promotion Period"),
                    "scope": st.column_config.TextColumn("Applicable Scope"),
                    "description": st.column_config.TextColumn("Description"),
                    "linked_orders": st.column_config.NumberColumn("Redeemed Orders", format="%d"),
                    "window_orders": st.column_config.NumberColumn("Orders in Window", format="%d"),
                    "units_sold": st.column_config.NumberColumn("Units", format="%d"),
                    "avg_discount_pct": st.column_config.NumberColumn("Avg Disc %", format="%.1f%%"),
                    "net_sales": st.column_config.NumberColumn("Net Revenue", format="$%.2f"),
                    "gross_profit": st.column_config.NumberColumn("Gross Profit", format="$%.2f"),
                    "gross_margin_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                },
            )
            st.download_button(
                label="Download Promotion Summary (CSV)",
                data=promo_summary.to_csv(index=False).encode("utf-8"),
                file_name="retailpulse_promotion_summary.csv",
                mime="text/csv",
            )
    else:
        st.info("No promotion catalog records found in `promotions_clean.csv`.")

    if promo_lines.empty:
        render_note_banner(
            "No completed orders with a linked `promo_id` fall within your active global filters. "
            "Adjust the date range to include Nov 1–28, 2025 to inspect PROMO1 activity."
        )
        return

    # ── Campaign vs. Baseline Comparison & Profitability Waterfall ───────────
    render_section_header(
        "Promotion vs. Ordinary Baseline & Profitability",
        "Separates gross revenue, discounts, refunds, net revenue, COGS, and resulting gross profit.",
    )
    col_cmp, col_wf = st.columns([1.15, 1.0], gap="medium")

    with col_cmp:
        with st.container(border=True):
            render_card_header(
                "Per-Order Comparison: Promo vs. Baseline",
                "Average value, discount cost, and profit generated per completed order.",
            )
            st.plotly_chart(
                chart_promo_vs_baseline(cmp_df, height=320),
                width="stretch",
                config={"displayModeBar": False},
            )

    with col_wf:
        with st.container(border=True):
            render_card_header(
                "Promotional Profitability Bridge (PROMO1)",
                "Decomposes promotional Gross Sales into Net Revenue and Gross Profit.",
            )
            if bundle.has_profit_data:
                p_gross = float(promo_lines["gross_sales"].sum())
                p_disc = float(promo_lines["discount_usd"].sum())
                p_ref = float(promo_lines["refund_usd"].sum())
                p_cogs = float(promo_lines["net_cogs"].sum())
                st.plotly_chart(
                    chart_promo_waterfall(p_gross, p_disc, p_ref, p_cogs, height=320),
                    width="stretch",
                    config={"displayModeBar": False},
                )
            else:
                st.info("Unit cost data is unavailable to compute promotional profitability.")

    # ── Discount Analysis ────────────────────────────────────────────────────
    render_section_header(
        "Discount Analysis",
        "Examine applied discount rates, order-level discount-to-revenue behavior, and category impact.",
    )
    d1, d2 = st.columns(2, gap="medium")
    with d1:
        with st.container(border=True):
            render_card_header(
                "Discount Amount vs. Order Net Revenue",
                "Each point represents one completed order; amber = promo-linked order.",
            )
            st.plotly_chart(
                chart_discount_vs_revenue(promo_df, height=320),
                width="stretch",
                config={"displayModeBar": False},
            )
    with d2:
        with st.container(border=True):
            render_card_header(
                "Applied Discount Rate Distribution",
                "Line-item counts by discount percentage of gross line sales.",
            )
            st.plotly_chart(
                chart_discount_distribution(promo_df, height=320),
                width="stretch",
                config={"displayModeBar": False},
            )

    # ── Category-Wise Promotional Performance & Same-Month YoY Check ─────────
    c_left, c_right = st.columns([1.2, 1.0], gap="medium")
    with c_left:
        with st.container(border=True):
            render_card_header(
                "Category-Wise Promotional Performance",
                "Net revenue, gross profit, and discount given on promo-linked items.",
            )
            if bundle.has_profit_data:
                st.plotly_chart(
                    chart_promo_category_breakdown(promo_lines, height=310),
                    width="stretch",
                    config={"displayModeBar": False},
                )
            else:
                st.info("Profit data unavailable for category breakdown.")

    with c_right:
        with st.container(border=True):
            render_card_header(
                "Same-Month Prior-Year Comparison",
                "Nov 2025 (PROMO1, 20% disc.) vs. Nov 2024 (ordinary 5% disc.) within active filters.",
            )
            all_promo_flagged = compute_promo_flag_df(bundle.completed_lines)
            nov_df = all_promo_flagged[
                all_promo_flagged["month_label"].isin(["Nov 2024", "Nov 2025"])
            ].copy()
            # Apply non-date dimensions from filtered view if user narrowed store/cat/channel/sku
            if "store_label" in df.columns and "store_label" in nov_df.columns:
                nov_df = nov_df[nov_df["store_label"].isin(df["store_label"].unique())]
            if "category_label" in df.columns and "category_label" in nov_df.columns:
                nov_df = nov_df[nov_df["category_label"].isin(df["category_label"].unique())]
            if "channel_label" in df.columns and "channel_label" in nov_df.columns:
                nov_df = nov_df[nov_df["channel_label"].isin(df["channel_label"].unique())]
            if "product_id" in df.columns and "product_id" in nov_df.columns:
                nov_df = nov_df[nov_df["product_id"].isin(df["product_id"].unique())]

            if not nov_df.empty:
                nov_tbl = nov_df.groupby("month_label", as_index=False).agg(
                    orders=("order_id", "nunique"),
                    units=("quantity", "sum"),
                    gross_sales=("gross_sales", "sum"),
                    discounts=("discount_usd", "sum"),
                    net_sales=("net_sales", "sum"),
                    gross_profit=("gross_profit", "sum"),
                ).sort_values("month_label")
                nov_tbl["margin_pct"] = (nov_tbl["gross_profit"] / nov_tbl["net_sales"]) * 100.0
                st.dataframe(
                    nov_tbl,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "month_label": st.column_config.TextColumn("Month"),
                        "orders": st.column_config.NumberColumn("Orders", format="%d"),
                        "units": st.column_config.NumberColumn("Units", format="%d"),
                        "gross_sales": st.column_config.NumberColumn("Gross", format="$%.2f"),
                        "discounts": st.column_config.NumberColumn("Discount", format="$%.2f"),
                        "net_sales": st.column_config.NumberColumn("Net Rev", format="$%.2f"),
                        "gross_profit": st.column_config.NumberColumn("Profit", format="$%.2f"),
                        "margin_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                    },
                )
                st.caption(
                    "Note: Based on 8 orders per November window — treat as directional observation, "
                    "not a causal estimate of promotion lift."
                )
            else:
                st.info("Nov 2024 / Nov 2025 comparison unavailable for the current non-date filters.")

    # ── Evidence-Based Insights ──────────────────────────────────────────────
    render_section_header(
        "Promotion Insights",
        "Observations supported strictly by verified promo_id transactions and cost data.",
    )
    promo_profit = float(promo_lines["gross_profit"].sum()) if bundle.has_profit_data else float("nan")
    promo_margin = (promo_profit / promo_sales * 100.0) if (bundle.has_profit_data and promo_sales > 0) else float("nan")
    base_margin = (
        float(baseline_lines["gross_profit"].sum()) / float(baseline_lines["net_sales"].sum()) * 100.0
        if (bundle.has_profit_data and not baseline_lines.empty and baseline_lines["net_sales"].sum() > 0)
        else float("nan")
    )
    top_promo_cat = (
        promo_lines.groupby("category_label", as_index=False)["net_sales"].sum().sort_values("net_sales", ascending=False).iloc[0]
        if "category_label" in promo_lines.columns
        else None
    )

    ins_cols = st.columns(4, gap="small")
    with ins_cols[0]:
        render_insight_card(
            "Single Active Campaign",
            f"PROMO1 — {format_currency(promo_sales)}",
            f"Only 1 promotion exists in the dataset. All {promo_orders} orders in its Nov 1–28, 2025 window "
            "show confirmed `promo_id` redemption.",
            tone="default",
        )
    with ins_cols[1]:
        render_insight_card(
            "Discount Depth",
            f"{format_percent(avg_promo_disc_pct, 1)} vs 5.0% baseline",
            f"PROMO1 gave {format_currency(promo_disc)} in total discounts across "
            f"{int(promo_lines['quantity'].sum())} units sold (4× the ordinary discount rate).",
            tone="warning",
        )
    with ins_cols[2]:
        if bundle.has_profit_data and top_promo_cat is not None:
            render_insight_card(
                "Top Promo Category",
                f"{top_promo_cat['category_label']} — {format_currency(top_promo_cat['net_sales'])}",
                f"Generated the highest promotional revenue share "
                f"({format_percent(float(top_promo_cat['net_sales']) / promo_sales * 100.0 if promo_sales > 0 else 0.0)} of PROMO1 sales).",
                tone="info",
            )
        else:
            render_insight_card("Top Promo Category", "Unavailable", "Category data missing.", tone="default")
    with ins_cols[3]:
        if bundle.has_profit_data and promo_sales > 0:
            margin_gap = promo_margin - base_margin if not pd.isna(base_margin) else 0.0
            render_insight_card(
                "Margin Compression",
                f"{format_percent(promo_margin, 2)} promo margin",
                f"{margin_gap:+.2f} pts vs. ordinary baseline ({format_percent(base_margin, 2)}), "
                f"resulting in {format_currency(promo_profit)} gross profit during PROMO1.",
                tone="negative" if margin_gap < 0 else "positive",
            )
        else:
            render_insight_card("Margin Impact", "Unavailable", "Cost data missing.", tone="default")


render_page()
