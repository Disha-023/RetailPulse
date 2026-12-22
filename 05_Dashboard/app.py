"""RetailPulse - Product Mix and Basket Analytics Engine (Stage 1).

Launch from project root:
    streamlit run 05_Dashboard/app.py
Or from inside 05_Dashboard/:
    streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st


# Ensure reliable imports regardless of the working directory used to launch Streamlit
DASHBOARD_DIR = Path(__file__).resolve().parent
if str(DASHBOARD_DIR) not in sys.path:
    sys.path.insert(0, str(DASHBOARD_DIR))

from components.sidebar import render_brand_header, render_sidebar_controls
from components.theme import apply_global_theme
from utils.data_loader import load_retailpulse_data


def _configure_page() -> None:
    st.set_page_config(
        page_title="RetailPulse | Retail Analytics",
        page_icon=":bar_chart:",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def main() -> None:
    _configure_page()
    apply_global_theme()

    # Load and validate existing project datasets (cached)
    try:
        bundle = load_retailpulse_data()
    except Exception as exc:  # noqa: BLE001 - graceful application-level error boundary
        st.error("RetailPulse encountered an unexpected error while loading datasets.")
        st.exception(exc)
        st.stop()

    # Render brand identity at the top of the sidebar before multipage navigation
    with st.sidebar:
        render_brand_header()

    # Register all six multipage analytics modules
    pages_dir = DASHBOARD_DIR / "pages"
    nav_pages = {
        "Core Performance": [
            st.Page(
                str(pages_dir / "1_Executive_Overview.py"),
                title="Executive Overview",
                icon=":material/space_dashboard:",
                default=True,
            ),
            st.Page(
                str(pages_dir / "2_Product_Analytics.py"),
                title="Product Intelligence",
                icon=":material/inventory_2:",
            ),
            st.Page(
                str(pages_dir / "3_Category_Insights.py"),
                title="Category Insights",
                icon=":material/category:",
            ),
        ],
        "Advanced Intelligence": [
            st.Page(
                str(pages_dir / "4_Market_Basket_Analysis.py"),
                title="Market Basket Intelligence",
                icon=":material/shopping_basket:",
            ),
            st.Page(
                str(pages_dir / "5_Seasonal_Analytics.py"),
                title="Seasonal Intelligence",
                icon=":material/calendar_month:",
            ),
            st.Page(
                str(pages_dir / "6_Promotion_Analytics.py"),
                title="Promotion Intelligence",
                icon=":material/local_offer:",
            ),
        ],
    }
    selected_page = st.navigation(nav_pages, position="sidebar")

    # Render synchronized global sidebar filters & data-status panel across all pages
    filtered_df, filter_meta = render_sidebar_controls(bundle)

    # Share active context cleanly with the selected page
    st.session_state["_rp_context"] = {
        "bundle": bundle,
        "filtered_df": filtered_df,
        "filter_meta": filter_meta,
    }

    # Alert gracefully if core granular dataset is missing/invalid
    tx_validation = bundle.validations.get("transactions_enriched")
    if tx_validation and not tx_validation.is_valid:
        st.warning(
            f"Primary sales dataset (`{tx_validation.dataset_name}`) is unavailable or invalid: "
            f"{'; '.join(tx_validation.errors)}. Displaying any available summary sections."
        )

    try:
        selected_page.run()
    except Exception as exc:  # noqa: BLE001 - protect UI from unhandled page exceptions
        st.error(f"An error occurred while rendering **{selected_page.title}**.")
        st.exception(exc)
    finally:
        # Clear ephemeral per-run context so standalone / direct page runs initialize cleanly
        st.session_state.pop("_rp_context", None)


if __name__ == "__main__":
    main()
