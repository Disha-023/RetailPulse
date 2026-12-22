"""Global reusable filter component synchronized across all dashboard pages."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st


_FILTER_KEYS = (
    "rp_filter_date_range",
    "rp_filter_stores",
    "rp_filter_categories",
    "rp_filter_channels",
    "rp_filter_products",
)


def _get_filter_defaults(df: pd.DataFrame) -> dict[str, Any]:
    """Derive sensible defaults from the available dataset."""
    defaults: dict[str, Any] = {
        "rp_filter_date_range": None,
        "rp_filter_stores": [],
        "rp_filter_categories": [],
        "rp_filter_channels": [],
        "rp_filter_products": [],
    }
    if df.empty:
        return defaults

    if "ordered_on" in df.columns and df["ordered_on"].notna().any():
        min_dt = df["ordered_on"].min().date()
        max_dt = df["ordered_on"].max().date()
        defaults["rp_filter_date_range"] = (min_dt, max_dt)

    if "store_label" in df.columns:
        defaults["rp_filter_stores"] = sorted(df["store_label"].dropna().astype(str).unique().tolist())

    if "category_label" in df.columns:
        defaults["rp_filter_categories"] = sorted(df["category_label"].dropna().astype(str).unique().tolist())

    if "channel_label" in df.columns:
        defaults["rp_filter_channels"] = sorted(df["channel_label"].dropna().astype(str).unique().tolist())

    if "product_id" in df.columns:
        defaults["rp_filter_products"] = sorted(df["product_id"].dropna().astype(str).unique().tolist())

    return defaults


def _reset_filters_callback(defaults: dict[str, Any]) -> None:
    for key in _FILTER_KEYS:
        if key in defaults and defaults[key] is not None:
            st.session_state[key] = defaults[key]


def render_global_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Render sidebar filters for available dimensions and return filtered DataFrame.

    Returns:
        filtered_df: Copy of `df` filtered by active selections.
        meta: Dict summarizing active filter state for headers/banners.
    """
    st.markdown('<div class="rp-sidebar-heading">Global Filters</div>', unsafe_allow_html=True)

    if df.empty:
        st.caption("No sales data available for filtering.")
        return df.copy(), {"active_filters": [], "is_filtered": False, "date_label": "Unavailable"}

    defaults = _get_filter_defaults(df)

    # Initialize session state keys once with full defaults
    for key, default_val in defaults.items():
        if key not in st.session_state and default_val is not None:
            st.session_state[key] = default_val

    filtered = df.copy()
    active_filters: list[str] = []
    date_label = "All Dates"

    # 1. Date Range filter
    if "ordered_on" in df.columns and df["ordered_on"].notna().any():
        min_dt: date = df["ordered_on"].min().date()
        max_dt: date = df["ordered_on"].max().date()

        current_range = st.session_state.get("rp_filter_date_range", (min_dt, max_dt))
        if isinstance(current_range, (tuple, list)) and len(current_range) == 2:
            # Clamp inside available range if dataset changed
            s_dt = max(min_dt, min(max_dt, current_range[0]))
            e_dt = max(min_dt, min(max_dt, current_range[1]))
            if s_dt > e_dt:
                s_dt, e_dt = min_dt, max_dt
            st.session_state["rp_filter_date_range"] = (s_dt, e_dt)
        else:
            st.session_state["rp_filter_date_range"] = (min_dt, max_dt)

        selected_dates = st.date_input(
            "Date Range",
            min_value=min_dt,
            max_value=max_dt,
            key="rp_filter_date_range",
        )

        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
            start_date, end_date = selected_dates[0], selected_dates[1]
        elif isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 1:
            start_date = end_date = selected_dates[0]
        elif isinstance(selected_dates, date):
            start_date = end_date = selected_dates
        else:
            start_date, end_date = min_dt, max_dt

        if start_date > end_date:
            start_date, end_date = end_date, start_date

        mask_date = (
            filtered["ordered_on"].notna()
            & (filtered["ordered_on"].dt.date >= start_date)
            & (filtered["ordered_on"].dt.date <= end_date)
        )
        filtered = filtered[mask_date]
        date_label = f"{start_date.strftime('%b %d, %Y')} – {end_date.strftime('%b %d, %Y')}"
        if start_date != min_dt or end_date != max_dt:
            active_filters.append(f"Dates: {date_label}")

    # 2. Store filter (only when column exists)
    if "store_label" in df.columns and df["store_label"].notna().any():
        store_opts = defaults["rp_filter_stores"]
        # Ensure existing state values remain valid options
        st.session_state["rp_filter_stores"] = [
            s for s in st.session_state.get("rp_filter_stores", store_opts) if s in store_opts
        ]
        selected_stores = st.multiselect(
            "Store",
            options=store_opts,
            key="rp_filter_stores",
            placeholder="Select store(s)...",
        )
        if len(selected_stores) == 0:
            filtered = filtered.iloc[0:0]
            active_filters.append("Store: None")
        elif len(selected_stores) < len(store_opts):
            filtered = filtered[filtered["store_label"].astype(str).isin(selected_stores)]
            active_filters.append(f"Store: {', '.join(selected_stores)}")

    # 3. Category filter
    if "category_label" in df.columns and df["category_label"].notna().any():
        cat_opts = defaults["rp_filter_categories"]
        st.session_state["rp_filter_categories"] = [
            c for c in st.session_state.get("rp_filter_categories", cat_opts) if c in cat_opts
        ]
        selected_cats = st.multiselect(
            "Product Category",
            options=cat_opts,
            key="rp_filter_categories",
            placeholder="Select category...",
        )
        if len(selected_cats) == 0:
            filtered = filtered.iloc[0:0]
            active_filters.append("Category: None")
        elif len(selected_cats) < len(cat_opts):
            filtered = filtered[filtered["category_label"].astype(str).isin(selected_cats)]
            active_filters.append(f"Category: {', '.join(selected_cats)}")

    # 4. Sales Channel filter
    if "channel_label" in df.columns and df["channel_label"].notna().any():
        chan_opts = defaults["rp_filter_channels"]
        st.session_state["rp_filter_channels"] = [
            ch for ch in st.session_state.get("rp_filter_channels", chan_opts) if ch in chan_opts
        ]
        selected_channels = st.multiselect(
            "Sales Channel",
            options=chan_opts,
            key="rp_filter_channels",
            placeholder="Select channel(s)...",
        )
        if len(selected_channels) == 0:
            filtered = filtered.iloc[0:0]
            active_filters.append("Channel: None")
        elif len(selected_channels) < len(chan_opts):
            filtered = filtered[filtered["channel_label"].astype(str).isin(selected_channels)]
            active_filters.append(f"Channel: {', '.join(selected_channels)}")

    # 5. Product / SKU filter
    if "product_id" in df.columns and df["product_id"].notna().any():
        prod_opts = defaults["rp_filter_products"]
        st.session_state["rp_filter_products"] = [
            p for p in st.session_state.get("rp_filter_products", prod_opts) if p in prod_opts
        ]
        selected_prods = st.multiselect(
            "Product / SKU",
            options=prod_opts,
            key="rp_filter_products",
            placeholder="All SKUs...",
        )
        if len(selected_prods) == 0:
            filtered = filtered.iloc[0:0]
            active_filters.append("SKU: None")
        elif len(selected_prods) < len(prod_opts):
            filtered = filtered[filtered["product_id"].astype(str).isin(selected_prods)]
            label_list = ", ".join(selected_prods[:4]) + ("..." if len(selected_prods) > 4 else "")
            active_filters.append(f"SKU: {label_list}")

    # Reset button
    st.button(
        "Reset Filters",
        width="stretch",
        on_click=_reset_filters_callback,
        args=(defaults,),
        disabled=(len(active_filters) == 0),
    )

    return filtered.copy(), {
        "active_filters": active_filters,
        "is_filtered": len(active_filters) > 0,
        "date_label": date_label,
    }
