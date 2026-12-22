"""Module 5: Seasonal and Temporal Analytics (Seasonal Intelligence) page."""

from __future__ import annotations

import math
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
    chart_category_seasonality,
    chart_monthly_orders_revenue,
    chart_quarterly_revenue,
    chart_weekday_performance,
    chart_yoy_comparison,
)
from components.theme import (
    apply_global_theme,
    render_card_header,
    render_insight_card,
    render_note_banner,
    render_page_header,
    render_section_header,
)
from utils.calculations import compute_yoy_comparison
from utils.data_loader import DataBundle, load_retailpulse_data
from utils.formatting import format_currency, format_percent
from utils.stage2_calculations import (
    compute_category_monthly_seasonality,
    compute_monthly_with_mom,
    compute_quarterly_summary,
    compute_temporal_kpis,
    compute_weekday_performance,
    compute_yoy_monthly_pivot,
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
        title="Seasonal Intelligence",
        subtitle="Understand when customers buy and identify changing retail demand patterns.",
        eyebrow="RETAILPULSE · TEMPORAL ANALYTICS",
        pills=[
            ("Calendar", "28-Day Months"),
            ("Period", filter_meta.get("date_label", "All Dates")),
            ("Currency", "USD ($)"),
        ],
    )

    if filter_meta.get("is_filtered") and filter_meta.get("active_filters"):
        render_note_banner("Active filters — " + "  |  ".join(filter_meta["active_filters"]))

    if df.empty:
        st.info("No completed sales records match the current filter selection. Click **Reset Filters** in the sidebar to restore the full view.")
        return

    if "ordered_on" not in df.columns or df["ordered_on"].isna().all():
        st.error("Order dates (`ordered_on`) are unavailable for temporal analytics.")
        return

    # ── Temporal KPI Cards ───────────────────────────────────────────────────
    tk = compute_temporal_kpis(df, bundle.calendar)
    kpi_items = [
        {
            "label": "Total Sales (Period)",
            "value": format_currency(tk["total_sales"]),
            "subtitle": f"{tk['active_order_days']} active order days",
            "icon": "revenue",
        },
        {
            "label": "Best Month",
            "value": str(tk["best_month_label"]),
            "subtitle": format_currency(tk["best_month_sales"]),
            "icon": "award",
        },
        {
            "label": "Best Weekday",
            "value": str(tk["best_weekday"]),
            "subtitle": format_currency(tk["best_weekday_sales"]),
            "icon": "calendar",
        },
        {
            "label": "Avg Daily Revenue",
            "value": format_currency(tk["avg_daily_calendar_rev"]),
            "subtitle": f"Across {tk['calendar_days']} calendar days ({format_currency(tk['avg_daily_active_rev'])}/order day)",
            "icon": "margin",
        },
        {
            "label": "Best Quarter",
            "value": str(tk["best_quarter_label"]),
            "subtitle": format_currency(tk["best_quarter_sales"]),
            "icon": "profit",
        },
    ]
    render_kpi_row(kpi_items, columns_per_row=5)

    monthly_df = compute_monthly_with_mom(df)
    wd_df = compute_weekday_performance(df)
    cat_m_df = compute_category_monthly_seasonality(df)
    q_df = compute_quarterly_summary(df)
    yoy_pivot = compute_yoy_monthly_pivot(df)
    yoy_stats = compute_yoy_comparison(df)

    # ── Monthly Sales Analysis ───────────────────────────────────────────────
    render_section_header(
        "Monthly Sales & Demand Trend",
        "Revenue, gross profit, and order count over time. Calendar note: source `calendar_clean.csv` uses uniform 28-day months (336 days/year).",
    )
    with st.container(border=True):
        st.plotly_chart(
            chart_monthly_orders_revenue(monthly_df, height=350),
            width="stretch",
            config={"displayModeBar": False},
        )
        with st.expander("View Monthly Breakdown Table & Download CSV"):
            m_cols = ["month_label", "orders", "units_sold", "net_sales"]
            if "gross_profit" in monthly_df.columns:
                m_cols.extend(["gross_profit", "gross_margin_pct"])
            m_cols.append("mom_rev_pct")
            st.dataframe(
                monthly_df[m_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "month_label": st.column_config.TextColumn("Month"),
                    "orders": st.column_config.NumberColumn("Orders", format="%d"),
                    "units_sold": st.column_config.NumberColumn("Units Sold", format="%d"),
                    "net_sales": st.column_config.NumberColumn("Net Revenue", format="$%.2f"),
                    "gross_profit": st.column_config.NumberColumn("Gross Profit", format="$%.2f"),
                    "gross_margin_pct": st.column_config.NumberColumn("Margin", format="%.2f%%"),
                    "mom_rev_pct": st.column_config.NumberColumn("MoM Revenue %", format="%+.1f%%"),
                },
            )
            st.download_button(
                label="Download Monthly Summary (CSV)",
                data=monthly_df[m_cols].to_csv(index=False).encode("utf-8"),
                file_name="retailpulse_monthly_temporal.csv",
                mime="text/csv",
            )

    # ── Weekday Performance & Quarterly Summary ──────────────────────────────
    render_section_header(
        "Weekday & Quarterly Patterns",
        "Observed distribution by day of week (Monday → Sunday) and calendar quarter.",
    )
    col_wd, col_q = st.columns([1.2, 1.0], gap="medium")

    with col_wd:
        with st.container(border=True):
            render_card_header(
                "Performance by Weekday",
                "Switch metric to compare revenue, order count, or unit volume.",
            )
            wd_metric_label = st.radio(
                "Weekday Metric",
                options=["Net Revenue", "Orders", "Units Sold"],
                horizontal=True,
                label_visibility="collapsed",
                key="rp_season_wd_metric",
            ) or "Net Revenue"
            wd_col_map = {"Net Revenue": "net_sales", "Orders": "orders", "Units Sold": "units_sold"}
            st.plotly_chart(
                chart_weekday_performance(wd_df, metric_col=wd_col_map.get(wd_metric_label, "net_sales"), height=295),
                width="stretch",
                config={"displayModeBar": False},
            )

    with col_q:
        with st.container(border=True):
            render_card_header(
                "Quarterly Revenue & Profit",
                "Aggregated performance per year-quarter.",
            )
            st.plotly_chart(
                chart_quarterly_revenue(q_df, height=330),
                width="stretch",
                config={"displayModeBar": False},
            )

    # ── Seasonal Patterns & YoY Comparison ───────────────────────────────────
    render_section_header(
        "Category Seasonality & Year-over-Year Comparison",
        "Observed monthly patterns across categories and years (two years of data show observed variation rather than statistically confirmed seasonality).",
    )
    col_cat_s, col_yoy = st.columns(2, gap="medium")

    with col_cat_s:
        with st.container(border=True):
            render_card_header(
                "Category Monthly Demand Profile",
                "Combined net revenue by calendar month (Jan–Dec) for each category.",
            )
            if not cat_m_df.empty:
                st.plotly_chart(
                    chart_category_seasonality(cat_m_df, height=325),
                    width="stretch",
                    config={"displayModeBar": False},
                )
            else:
                st.info("Category seasonality requires category and date fields.")

    with col_yoy:
        with st.container(border=True):
            render_card_header(
                "Year-over-Year Monthly Revenue",
                "Direct monthly revenue comparison across years in the selected period.",
            )
            if not yoy_pivot.empty and yoy_stats["prior_year"] is not None:
                st.plotly_chart(
                    chart_yoy_comparison(yoy_pivot, height=325),
                    width="stretch",
                    config={"displayModeBar": False},
                )
            else:
                st.info(
                    "Year-over-Year comparison requires at least 2 years with 6+ active months each "
                    "in the selected date range."
                )

    # ── Data-Driven Temporal Insights ────────────────────────────────────────
    render_section_header(
        "Seasonal & Temporal Insights",
        "Evidence-based observations calculated directly from filtered transactions.",
    )
    low_m = monthly_df.loc[monthly_df["net_sales"].idxmin()]
    high_m = monthly_df.loc[monthly_df["net_sales"].idxmax()]
    low_wd = wd_df.loc[wd_df["net_sales"].idxmin()]
    high_wd = wd_df.loc[wd_df["net_sales"].idxmax()]

    ins_cols = st.columns(4, gap="small")
    with ins_cols[0]:
        render_insight_card(
            "Peak Sales Month",
            f"{high_m['month_label']} — {format_currency(high_m['net_sales'])}",
            f"Generated {int(high_m['orders'])} orders and {int(high_m['units_sold'])} units sold.",
            tone="positive",
        )
    with ins_cols[1]:
        render_insight_card(
            "Weakest Sales Month",
            f"{low_m['month_label']} — {format_currency(low_m['net_sales'])}",
            f"Lowest monthly revenue ({int(low_m['orders'])} orders). Gap vs. peak month is "
            f"{format_currency(high_m['net_sales'] - low_m['net_sales'])}.",
            tone="warning",
        )
    with ins_cols[2]:
        spread_pct = (
            ((high_wd["net_sales"] - low_wd["net_sales"]) / low_wd["net_sales"] * 100.0)
            if low_wd["net_sales"] > 0
            else 0.0
        )
        render_insight_card(
            "Weekday Range",
            f"{high_wd['weekday']} leads ({format_currency(high_wd['net_sales'])})",
            f"Highest weekday is {format_percent(spread_pct)} above lowest ({low_wd['weekday']}: "
            f"{format_currency(low_wd['net_sales'])}). Demand is relatively even across days.",
            tone="info",
        )
    with ins_cols[3]:
        latest_yr = yoy_stats["latest_year"]
        prior_yr = yoy_stats["prior_year"]
        rev_pct = yoy_stats["revenue_pct"]
        ord_pct = yoy_stats["orders_pct"]
        unit_pct = yoy_stats["units_pct"]
        if (
            latest_yr is not None
            and prior_yr is not None
            and rev_pct is not None
            and not math.isnan(rev_pct)
        ):
            yoy_tone = "positive" if rev_pct >= 0 else "negative"
            ord_txt = f"{ord_pct:+.1f}%" if (ord_pct is not None and not math.isnan(ord_pct)) else "N/A"
            unit_txt = f"{unit_pct:+.1f}%" if (unit_pct is not None and not math.isnan(unit_pct)) else "N/A"
            render_insight_card(
                "YoY Revenue Change",
                f"{rev_pct:+.1f}% ({int(latest_yr)} vs {int(prior_yr)})",
                f"Orders changed {ord_txt} and units sold changed {unit_txt} "
                "over comparable periods.",
                tone=yoy_tone,
            )
        else:
            render_insight_card(
                "YoY Coverage Note",
                "Insufficient multi-year span",
                "Select a date range covering at least 6 months in two years to enable YoY comparison.",
                tone="default",
            )


render_page()
