"""Module 4: Market Basket Analysis (Market Basket Intelligence) page."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st


DASHBOARD_DIR = Path(__file__).resolve().parent.parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.charts import PRIMARY, SECONDARY
from components.kpi_cards import render_kpi_row
from components.sidebar import render_sidebar_controls
from components.stage2_charts import (
    chart_basket_size_distribution,
    chart_lift_distribution,
    chart_support_confidence_scatter,
    chart_top_rules_bar,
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
from utils.formatting import format_number, format_percent
from utils.stage2_calculations import (
    build_sku_label_map,
    compute_basket_size_distribution,
    filter_basket_rules,
    get_cross_sell_recommendations,
    normalize_basket_rules,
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
        title="Market Basket Intelligence",
        subtitle="Discover purchasing patterns and uncover cross-selling opportunities.",
        eyebrow="RETAILPULSE · ASSOCIATION ANALYTICS",
        pills=[
            ("Basis", "Precomputed Rules"),
            ("Scope", "Completed Orders (186)"),
            ("Catalog", "SKU + Category"),
        ],
    )

    if filter_meta.get("is_filtered"):
        render_note_banner(
            "Association rules are loaded from precomputed project outputs across all 186 completed orders "
            "(global sidebar filters apply dynamically to the Basket Size Distribution below)."
        )

    sku_map = build_sku_label_map(bundle.products)

    has_apriori = not bundle.basket_rules.empty
    has_pairs = not bundle.basket_pair_rules.empty
    if not has_apriori and not has_pairs:
        st.error(
            "No association rule files (`python_basket_association_rules.csv` or `basket_analysis_rules.csv`) "
            "could be loaded."
        )
        return

    # ── Rule Source Toggle & Threshold Controls ──────────────────────────────
    source_options: dict[str, str] = {}
    if has_apriori:
        source_options["Multi-Item Apriori Rules (python_basket_association_rules.csv)"] = "apriori"
    if has_pairs:
        source_options["1-to-1 Product Pairs (basket_analysis_rules.csv)"] = "pairs"

    with st.container(border=True):
        c_src, c_sort, c_search = st.columns([1.6, 0.9, 1.1], gap="small")
        with c_src:
            selected_source_label = st.selectbox(
                "Rule Dataset Source",
                options=list(source_options.keys()),
                key="rp_mba_source",
            ) or list(source_options.keys())[0]
            source_key = source_options[selected_source_label]
        with c_sort:
            sort_choice = st.selectbox(
                "Sort Rules By",
                options=["Lift (Highest First)", "Confidence (Highest First)", "Support (Highest First)"],
                key="rp_mba_sort",
            ) or "Lift (Highest First)"
        with c_search:
            search_raw = st.text_input(
                "Search SKU or Category",
                placeholder="e.g., P01, P02, Grocery...",
                key="rp_mba_search",
            )
            search_q = (search_raw or "").strip()

        all_rules = normalize_basket_rules(bundle.basket_rules, bundle.basket_pair_rules, sku_map, source=source_key)
        raw_max_sup = float(all_rules["support_pct"].max()) if not all_rules.empty else 25.0
        raw_max_lift = float(all_rules["lift"].max()) if not all_rules.empty else 3.0
        slider_max_sup = max(0.5, round(raw_max_sup, 1))
        slider_max_lift = max(0.1, round(raw_max_lift, 2))
        default_lift = min(1.0, slider_max_lift) if source_key == "apriori" else 0.0

        f1, f2, f3 = st.columns(3, gap="medium")
        with f1:
            min_sup = st.slider(
                "Minimum Support (%)",
                min_value=0.0,
                max_value=slider_max_sup,
                value=0.0,
                step=0.5,
                key=f"rp_mba_min_sup_{source_key}",
            )
        with f2:
            min_conf = st.slider(
                "Minimum Confidence (%)",
                min_value=0.0,
                max_value=100.0,
                value=0.0,
                step=2.5,
                key=f"rp_mba_min_conf_{source_key}",
            )
        with f3:
            min_lift = st.slider(
                "Minimum Lift (x)",
                min_value=0.0,
                max_value=slider_max_lift,
                value=default_lift,
                step=0.05,
                key=f"rp_mba_min_lift_{source_key}",
            )

    rules_df = filter_basket_rules(all_rules, min_sup, min_conf, min_lift, search_q)
    sort_col_map = {
        "Lift (Highest First)": "lift",
        "Confidence (Highest First)": "confidence_pct",
        "Support (Highest First)": "support_pct",
    }
    if not rules_df.empty:
        rules_df = rules_df.sort_values(
            [sort_col_map.get(sort_choice, "lift"), "confidence_pct", "support_pct"],
            ascending=False,
        ).reset_index(drop=True)

    # ── KPI Cards ────────────────────────────────────────────────────────────
    if not rules_df.empty:
        strongest = rules_df.sort_values(["lift", "confidence_pct"], ascending=False).iloc[0]
        kpi_items = [
            {
                "label": "Total Association Rules",
                "value": format_number(len(rules_df)),
                "subtitle": f"Of {len(all_rules)} in active dataset",
                "icon": "basket",
            },
            {
                "label": "Average Support",
                "value": format_percent(rules_df["support_pct"].mean(), 2),
                "subtitle": "Share of orders containing rule",
                "icon": "units",
            },
            {
                "label": "Average Confidence",
                "value": format_percent(rules_df["confidence_pct"].mean(), 2),
                "subtitle": "Conditional co-purchase rate",
                "icon": "margin",
            },
            {
                "label": "Average Lift",
                "value": f"{rules_df['lift'].mean():.2f}x",
                "subtitle": ">1.0x indicates positive association",
                "icon": "link",
            },
            {
                "label": "Strongest Rule (Lift)",
                "value": f"{strongest['lift']:.2f}x",
                "subtitle": str(strongest["rule_label"]),
                "icon": "award",
            },
        ]
    else:
        kpi_items = [
            {"label": "Total Association Rules", "value": "0", "subtitle": "Adjust threshold sliders", "icon": "basket"},
            {"label": "Average Support", "value": "N/A", "subtitle": "No matching rules", "icon": "units"},
            {"label": "Average Confidence", "value": "N/A", "subtitle": "No matching rules", "icon": "margin"},
            {"label": "Average Lift", "value": "N/A", "subtitle": "No matching rules", "icon": "link"},
            {"label": "Strongest Rule (Lift)", "value": "N/A", "subtitle": "No matching rules", "icon": "award"},
        ]

    render_kpi_row(kpi_items, columns_per_row=5)

    if rules_df.empty:
        st.info("No association rules match the selected thresholds or search term. Lower the minimum Lift/Confidence/Support sliders to view rules.")
    else:
        # ── Rule Explorer Table + CSV Download ───────────────────────────────
        render_section_header(
            "Association Rule Explorer",
            "Note: Source catalog provides SKU IDs and categories only (no descriptive product names). Association reflects co-occurrence, not causation.",
        )
        with st.container(border=True):
            cols_show = ["antecedent_label", "consequent_label"]
            if "pair_count" in rules_df.columns:
                cols_show.append("pair_count")
            cols_show.extend(["support_pct", "confidence_pct", "lift"])

            st.dataframe(
                rules_df[cols_show],
                width="stretch",
                hide_index=True,
                column_config={
                    "antecedent_label": st.column_config.TextColumn("Antecedents (If Basket Contains)"),
                    "consequent_label": st.column_config.TextColumn("Consequents (Also Appears)"),
                    "pair_count": st.column_config.NumberColumn("Orders Together", format="%d"),
                    "support_pct": st.column_config.NumberColumn("Support", format="%.2f%%"),
                    "confidence_pct": st.column_config.NumberColumn("Confidence", format="%.2f%%"),
                    "lift": st.column_config.NumberColumn("Lift", format="%.2fx"),
                },
            )

            export_df = rules_df[cols_show].copy()
            csv_bytes = export_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Filtered Rules (CSV)",
                data=csv_bytes,
                file_name=f"retailpulse_basket_rules_{source_key}.csv",
                mime="text/csv",
            )

        # ── Visualisations ───────────────────────────────────────────────────
        render_section_header(
            "Association Rule Visualisations",
            "Compare strength (Lift), predictability (Confidence), and order reach (Support).",
        )
        r1_left, r1_right = st.columns(2, gap="medium")
        with r1_left:
            with st.container(border=True):
                render_card_header("Top 10 Rules by Lift", "Strongest co-occurrence relative to random chance.")
                st.plotly_chart(
                    chart_top_rules_bar(rules_df, "lift", "Lift (x)", bar_color=PRIMARY, top_n=10, is_pct=False),
                    width="stretch",
                    config={"displayModeBar": False},
                )
        with r1_right:
            with st.container(border=True):
                render_card_header("Top 10 Rules by Confidence", "Highest conditional co-purchase frequency.")
                st.plotly_chart(
                    chart_top_rules_bar(rules_df, "confidence_pct", "Confidence (%)", bar_color=SECONDARY, top_n=10, is_pct=True),
                    width="stretch",
                    config={"displayModeBar": False},
                )

        r2_left, r2_right = st.columns([1.25, 1.0], gap="medium")
        with r2_left:
            with st.container(border=True):
                render_card_header(
                    "Support vs. Confidence Scatter",
                    "Marker size and color represent Lift; top-right rules combine reach and strength.",
                )
                st.plotly_chart(
                    chart_support_confidence_scatter(rules_df, height=350),
                    width="stretch",
                    config={"displayModeBar": False},
                )
        with r2_right:
            with st.container(border=True):
                render_card_header(
                    "Lift Distribution",
                    "Rules to the right of 1.0x co-occur more often than expected independently.",
                )
                st.plotly_chart(
                    chart_lift_distribution(rules_df, height=350),
                    width="stretch",
                    config={"displayModeBar": False},
                )

        with st.expander("How to interpret Support, Confidence, and Lift"):
            st.markdown(
                """
                - **Support (%)**: Percentage of all completed orders containing *both* the antecedent and consequent products.
                - **Confidence (%)**: Among orders containing the antecedent, the percentage that also contain the consequent.
                - **Lift (x)**: How much more likely the products appear together compared with being purchased independently (`1.0x` = independent, `>1.0x` = positive association, `<1.0x` = negative association).
                - **Association ≠ Causation**: High lift means items tend to appear in the same baskets; it does *not* prove buying one item caused the customer to buy the other.
                """
            )

    # ── Product Combination Analysis (1-to-1 Pairs) ──────────────────────────
    if has_pairs:
        render_section_header(
            "Product Combination Analysis (1-to-1 Pairs)",
            "Exact pairwise co-occurrence counts from `basket_analysis_rules.csv` — association only, not causation.",
        )
        pairs_all = normalize_basket_rules(bundle.basket_rules, bundle.basket_pair_rules, sku_map, source="pairs")
        # Deduplicate symmetric pairs (A+B vs B+A) for the combination view? Keep directed rules clearly labeled as Product A -> Product B!
        top_pairs = pairs_all[pairs_all["lift"] > 1.0].head(15).copy()
        if top_pairs.empty:
            top_pairs = pairs_all.head(15).copy()
        with st.container(border=True):
            render_card_header(
                "Strongest Directed Product Pairs (Lift > 1.0x)",
                "Shows Product A → Product B co-occurrence counts and strength metrics.",
            )
            st.dataframe(
                top_pairs[["antecedent_label", "consequent_label", "pair_count", "support_pct", "confidence_pct", "lift"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "antecedent_label": st.column_config.TextColumn("Product A (Antecedent)"),
                    "consequent_label": st.column_config.TextColumn("Product B (Consequent)"),
                    "pair_count": st.column_config.NumberColumn("Orders Together", format="%d"),
                    "support_pct": st.column_config.NumberColumn("Support", format="%.2f%%"),
                    "confidence_pct": st.column_config.NumberColumn("Confidence", format="%.2f%%"),
                    "lift": st.column_config.NumberColumn("Lift", format="%.2fx"),
                },
            )

    # ── Cross-Sell Intelligence ──────────────────────────────────────────────
    render_section_header(
        "Cross-Sell Intelligence",
        "Select a product SKU to inspect associated bundling and cross-sell candidates from actual rules.",
    )
    with st.container(border=True):
        all_skus = sorted(sku_map.keys()) if sku_map else sorted(df["product_id"].dropna().astype(str).unique().tolist())
        sel_col, info_col = st.columns([1.0, 2.2], gap="medium")
        with sel_col:
            selected_sku = st.selectbox(
                "Selected Product (SKU)",
                options=all_skus,
                format_func=lambda s: sku_map.get(s, s),
                key="rp_mba_cross_sell_sku",
            ) or (all_skus[0] if all_skus else "")
            pos_only = st.checkbox(
                "Only show positive associations (Lift > 1.0x)",
                value=True,
                key="rp_mba_pos_only",
            )

        # Combine recommendations cleanly using exact active source (multi-item or pairs)
        rec_source_df = normalize_basket_rules(
            bundle.basket_rules, bundle.basket_pair_rules, sku_map, source="apriori" if has_apriori else "pairs"
        )
        recs = get_cross_sell_recommendations(rec_source_df, selected_sku)
        if pos_only and not recs.empty:
            recs = recs[recs["lift"] > 1.0].reset_index(drop=True)

        # Also pull direct 1-to-1 pair recs for clarity if Apriori lacks a direct match
        pair_recs = pd.DataFrame()
        if has_pairs:
            pair_norm = normalize_basket_rules(bundle.basket_rules, bundle.basket_pair_rules, sku_map, source="pairs")
            pair_recs = get_cross_sell_recommendations(pair_norm, selected_sku)
            if pos_only and not pair_recs.empty:
                pair_recs = pair_recs[pair_recs["lift"] > 1.0].reset_index(drop=True)

        with info_col:
            if not recs.empty:
                st.markdown(f"**Associated recommendations when basket includes `{sku_map.get(selected_sku, selected_sku)}`:**")
                st.dataframe(
                    recs[["antecedent_label", "consequent_label", "support_pct", "confidence_pct", "lift"]].head(10),
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "antecedent_label": st.column_config.TextColumn("Basket Contains"),
                        "consequent_label": st.column_config.TextColumn("Recommended Item(s)"),
                        "support_pct": st.column_config.NumberColumn("Support", format="%.2f%%"),
                        "confidence_pct": st.column_config.NumberColumn("Confidence", format="%.2f%%"),
                        "lift": st.column_config.NumberColumn("Lift", format="%.2fx"),
                    },
                )
            elif not pair_recs.empty:
                st.markdown(f"**Direct 1-to-1 pair associations for `{sku_map.get(selected_sku, selected_sku)}`:**")
                st.dataframe(
                    pair_recs[["consequent_label", "pair_count", "support_pct", "confidence_pct", "lift"]].head(10),
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "consequent_label": st.column_config.TextColumn("Recommended Item"),
                        "pair_count": st.column_config.NumberColumn("Orders Together", format="%d"),
                        "support_pct": st.column_config.NumberColumn("Support", format="%.2f%%"),
                        "confidence_pct": st.column_config.NumberColumn("Confidence", format="%.2f%%"),
                        "lift": st.column_config.NumberColumn("Lift", format="%.2fx"),
                    },
                )
            else:
                st.info(
                    f"No matching association rules with Lift > 1.0x were found for "
                    f"**{sku_map.get(selected_sku, selected_sku)}**. Uncheck the positive-lift filter "
                    f"above to inspect lower-lift co-occurrences."
                )

    # ── Basket Size Analysis by Segment ──────────────────────────────────────
    render_section_header(
        "Basket Size Analysis by Segment",
        "Measured as distinct unreturned (kept) SKUs per completed order — reconciled against `basket_size_by_segment.csv`.",
    )
    bs_summary = bundle.basket_size_by_segment.copy()
    dist_df = compute_basket_size_distribution(df)

    bs_left, bs_right = st.columns([1.25, 1.0], gap="medium")
    with bs_left:
        with st.container(border=True):
            render_card_header(
                "Basket Size Distribution (Filtered Completed Orders)",
                "Order count by distinct kept SKU count across customer segments.",
            )
            if not dist_df.empty:
                st.plotly_chart(
                    chart_basket_size_distribution(dist_df, height=300),
                    width="stretch",
                    config={"displayModeBar": False},
                )
            else:
                st.info("No completed orders match the active global filters for basket distribution.")

    with bs_right:
        with st.container(border=True):
            render_card_header(
                "Segment Summary (Precomputed)",
                "Source: `05_Dashboard/basket_size_by_segment.csv` (all 186 completed orders).",
            )
            if not bs_summary.empty:
                bs_show = bs_summary.copy()
                bs_show["segment"] = bs_show["segment"].astype(str).str.title()
                st.dataframe(
                    bs_show,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "segment": st.column_config.TextColumn("Segment"),
                        "total_orders": st.column_config.NumberColumn("Orders", format="%d"),
                        "average_basket_size": st.column_config.NumberColumn("Avg Kept SKUs", format="%.2f"),
                        "min_products": st.column_config.NumberColumn("Min", format="%d"),
                        "max_products": st.column_config.NumberColumn("Max", format="%d"),
                    },
                )
                # Data-driven insight comparing segments
                if len(bs_show) >= 2:
                    s_top = bs_show.sort_values("average_basket_size", ascending=False).iloc[0]
                    s_low = bs_show.sort_values("average_basket_size", ascending=False).iloc[-1]
                    diff = float(s_top["average_basket_size"]) - float(s_low["average_basket_size"])
                    render_insight_card(
                        "Segment Behaviour",
                        f"{s_top['segment']} averages {s_top['average_basket_size']:.2f} kept SKUs",
                        f"That is +{diff:.2f} SKUs/order higher than {s_low['segment']} "
                        f"({s_low['average_basket_size']:.2f}), which recorded all 24 returned items "
                        f"(minimum basket dropped to {int(s_low['min_products'])} SKUs).",
                        tone="info",
                    )
            else:
                st.info("`basket_size_by_segment.csv` is unavailable.")


render_page()
