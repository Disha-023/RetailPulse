"""Sidebar chrome for RetailPulse: brand identity, global filters, and diagnostics."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from components.filters import render_global_filters
from utils.data_loader import DataBundle


def render_brand_header() -> None:
    """Render the RetailPulse logo mark and tagline in the sidebar."""
    st.markdown(
        """
        <div class="rp-brand">
            <div class="rp-brand-mark">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                    <path d="M4 17V10M10 17V7M16 17v-5M20 17V5" stroke="#ffffff" stroke-width="2.4" stroke-linecap="round"/>
                    <circle cx="20" cy="5" r="2" fill="#a5b4fc"/>
                </svg>
            </div>
            <div>
                <div class="rp-brand-title">RETAILPULSE</div>
                <div class="rp-brand-tagline">Product Intelligence. Smarter Retail Decisions.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_data_status_panel(bundle: DataBundle) -> None:
    """Collapsible data-quality & reconciliation summary in the sidebar."""
    with st.expander("Data Quality & Sources", expanded=False):
        ok_count = sum(1 for v in bundle.validations.values() if v.is_valid)
        total_count = len(bundle.validations)
        st.caption(f"Loaded datasets: **{ok_count}/{total_count}** valid")
        st.caption(
            f"Completed orders: **{bundle.total_order_count - bundle.cancelled_order_count}** "
            f"(excluded **{bundle.cancelled_order_count}** cancelled orders / {bundle.cancelled_line_count} lines)"
        )
        st.caption("Currency: **USD ($)** — matched to source `*_usd` columns.")
        if not bundle.has_product_names:
            st.caption("SKU note: Source catalog uses IDs (`P01`–`P12`); no product names exist.")

        if bundle.reconciliation:
            all_matched = all(bool(item["matched"]) for item in bundle.reconciliation.values())
            status_txt = "All summary CSVs reconciled" if all_matched else "Reconciliation variance detected"
            st.caption(f"Audit: **{status_txt}**")
            for name, info in bundle.reconciliation.items():
                icon = "✓" if info["matched"] else "!"
                st.caption(f"{icon} `{name}` — {info['note']}")

        for v in bundle.validations.values():
            if not v.is_valid or v.errors:
                st.error(f"{v.dataset_name}: {'; '.join(v.errors)}")
            elif v.duplicate_rows > 0:
                st.warning(f"{v.dataset_name}: {v.duplicate_rows} duplicate row(s) detected.")
            elif v.type_warnings:
                st.warning(f"{v.dataset_name}: {'; '.join(v.type_warnings)}")


def render_sidebar_controls(bundle: DataBundle) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Render sidebar filter section, diagnostics, and footer after navigation."""
    with st.sidebar:
        filtered_df, filter_meta = render_global_filters(bundle.completed_lines)
        render_data_status_panel(bundle)
        st.markdown(
            """
            <div class="rp-sidebar-footer">
                <span class="rp-sidebar-badge">FULL SUITE · 6 MODULES</span><br/>
                Executive, Product, Category, Basket,<br/>
                Seasonal &amp; Promotion Intelligence.
            </div>
            """,
            unsafe_allow_html=True,
        )
    return filtered_df, filter_meta
