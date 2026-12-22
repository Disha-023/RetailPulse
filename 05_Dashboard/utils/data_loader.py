"""Reusable cached data-loading module for RetailPulse.

Resolves paths reliably relative to this file so the dashboard works whether
launched from the project root (`streamlit run 05_Dashboard/app.py`) or from
inside `05_Dashboard/` (`streamlit run app.py`).

Reuses existing project CSVs directly without duplicating or modifying them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import pandas as pd
import streamlit as st

from utils.data_validation import ValidationResult, validate_dataframe
from utils.formatting import (
    format_category_label,
    format_channel_label,
    format_region_label,
    format_store_label,
)


DASHBOARD_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = DASHBOARD_DIR.parent

# Centralized dataset registry (Stage 2 datasets included for easy extension)
DATA_PATHS: dict[str, Path] = {
    "transactions_enriched": PROJECT_ROOT / "03_Transformed_Data" / "transformed_retail_dataset.csv",
    "products": PROJECT_ROOT / "01_Raw_Data" / "products_clean.csv",
    "stores": PROJECT_ROOT / "01_Raw_Data" / "stores_clean.csv",
    "calendar": PROJECT_ROOT / "01_Raw_Data" / "calendar_clean.csv",
    "promotions": PROJECT_ROOT / "01_Raw_Data" / "promotions_clean.csv",
    "product_performance": DASHBOARD_DIR / "product_performance.csv",
    "category_performance": DASHBOARD_DIR / "category_performance.csv",
    "monthly_sales_trend": DASHBOARD_DIR / "monthly_sales_trend.csv",
    "store_performance": DASHBOARD_DIR / "store_performance.csv",
    "channel_performance": DASHBOARD_DIR / "channel_performance.csv",
    # Stage 2 modules
    "basket_rules": DASHBOARD_DIR / "python_basket_association_rules.csv",
    "basket_pair_rules": PROJECT_ROOT / "04_Basket_Analysis" / "basket_analysis_rules.csv",
    "basket_size_by_segment": DASHBOARD_DIR / "basket_size_by_segment.csv",
}


@dataclass
class DataBundle:
    """Container for validated RetailPulse datasets and diagnostics."""

    sales_lines: pd.DataFrame = field(default_factory=pd.DataFrame)
    completed_lines: pd.DataFrame = field(default_factory=pd.DataFrame)
    products: pd.DataFrame = field(default_factory=pd.DataFrame)
    stores: pd.DataFrame = field(default_factory=pd.DataFrame)
    calendar: pd.DataFrame = field(default_factory=pd.DataFrame)
    promotions: pd.DataFrame = field(default_factory=pd.DataFrame)
    basket_rules: pd.DataFrame = field(default_factory=pd.DataFrame)
    basket_pair_rules: pd.DataFrame = field(default_factory=pd.DataFrame)
    basket_size_by_segment: pd.DataFrame = field(default_factory=pd.DataFrame)
    product_performance: pd.DataFrame = field(default_factory=pd.DataFrame)
    category_performance: pd.DataFrame = field(default_factory=pd.DataFrame)
    monthly_sales_trend: pd.DataFrame = field(default_factory=pd.DataFrame)
    store_performance: pd.DataFrame = field(default_factory=pd.DataFrame)
    channel_performance: pd.DataFrame = field(default_factory=pd.DataFrame)
    validations: dict[str, ValidationResult] = field(default_factory=dict)
    reconciliation: dict[str, dict[str, float | bool | str]] = field(default_factory=dict)
    has_profit_data: bool = False
    has_category_data: bool = False
    has_store_data: bool = False
    has_channel_data: bool = False
    has_product_names: bool = False
    cancelled_order_count: int = 0
    cancelled_line_count: int = 0
    total_order_count: int = 0


def _read_and_validate(
    key: str,
    dataset_label: str,
    required_columns: Iterable[str] = (),
    numeric_columns: Iterable[str] = (),
    date_columns: Iterable[str] = (),
    allow_null_columns: Iterable[str] = (),
) -> tuple[pd.DataFrame, ValidationResult]:
    path = DATA_PATHS[key]
    if not path.exists():
        return validate_dataframe(
            df=None,
            dataset_name=dataset_label,
            exists=False,
            file_error=f"File not found: {path}",
        )
    try:
        raw_df = pd.read_csv(path)
    except Exception as exc:  # noqa: BLE001 - surface clear file read error
        return validate_dataframe(
            df=None,
            dataset_name=dataset_label,
            exists=True,
            file_error=f"Unable to read {path.name}: {exc}",
        )

    return validate_dataframe(
        df=raw_df,
        dataset_name=dataset_label,
        required_columns=required_columns,
        numeric_columns=numeric_columns,
        date_columns=date_columns,
        allow_null_columns=allow_null_columns,
        exists=True,
    )


def _enrich_sales_lines(
    sales_df: pd.DataFrame,
    products_df: pd.DataFrame,
    stores_df: pd.DataFrame,
) -> pd.DataFrame:
    """Enrich transformed line items with product category, list price, and store region.

    Calculates line-level metrics matching existing RetailPulse SQL / dashboard logic:
      - net_qty       = quantity - returned_qty
      - gross_sales   = quantity * unit_price_usd
      - net_sales     = gross_sales - discount_usd - refund_usd
      - net_cogs      = net_qty * unit_cost_usd
      - gross_profit  = net_sales - net_cogs
    """
    if sales_df.empty:
        return sales_df.copy()

    df = sales_df.copy()

    # Standardize key strings for reliable joins
    for id_col in ("line_id", "order_id", "customer_id", "product_id", "store_id", "channel", "segment", "status"):
        if id_col in df.columns:
            df[id_col] = df[id_col].astype("string").str.strip()

    # Join product attributes (category, unit_list_price_usd) without fabricating names
    if not products_df.empty and "product_id" in products_df.columns:
        prod_cols = [c for c in ("product_id", "category", "unit_list_price_usd", "product_name") if c in products_df.columns]
        prod_lookup = products_df[prod_cols].copy()
        prod_lookup["product_id"] = prod_lookup["product_id"].astype("string").str.strip()
        prod_lookup = prod_lookup.drop_duplicates(subset=["product_id"])
        df = df.merge(prod_lookup, on="product_id", how="left")

    # Join store region metadata
    if not stores_df.empty and "store_id" in stores_df.columns:
        store_cols = [c for c in ("store_id", "region") if c in stores_df.columns]
        store_lookup = stores_df[store_cols].copy()
        store_lookup["store_id"] = store_lookup["store_id"].astype("string").str.strip()
        store_lookup = store_lookup.drop_duplicates(subset=["store_id"])
        df = df.merge(store_lookup, on="store_id", how="left")

    # Clean display labels (derived strictly from existing fields)
    if "category" in df.columns:
        df["category_label"] = df["category"].fillna("Unknown").map(lambda v: format_category_label(str(v)))
    if "channel" in df.columns:
        df["channel_label"] = df["channel"].fillna("Unknown").map(lambda v: format_channel_label(str(v)))
    if "segment" in df.columns:
        df["segment_label"] = df["segment"].fillna("Unknown").map(lambda v: str(v).strip().title())
    if "region" in df.columns and "store_id" in df.columns:
        df["region_label"] = df["region"].fillna("").map(lambda v: format_region_label(str(v)) if str(v).strip() else "")
        df["store_label"] = [
            format_store_label(str(sid), str(reg) if str(reg).strip() else None)
            for sid, reg in zip(df["store_id"], df["region"].fillna(""))
        ]
    elif "store_id" in df.columns:
        df["store_label"] = df["store_id"].astype("string")

    # Line-level financial metrics (never invent missing inputs)
    if {"quantity", "unit_price_usd"}.issubset(df.columns):
        df["gross_sales"] = df["quantity"] * df["unit_price_usd"]

    if {"quantity", "returned_qty"}.issubset(df.columns):
        df["net_qty"] = df["quantity"] - df["returned_qty"]
    elif "quantity" in df.columns:
        df["net_qty"] = df["quantity"]

    if "gross_sales" in df.columns:
        discount = df["discount_usd"] if "discount_usd" in df.columns else 0.0
        refund = df["refund_usd"] if "refund_usd" in df.columns else 0.0
        df["net_sales"] = df["gross_sales"] - discount - refund

    if {"net_qty", "unit_cost_usd"}.issubset(df.columns):
        df["net_cogs"] = df["net_qty"] * df["unit_cost_usd"]

    if {"net_sales", "net_cogs"}.issubset(df.columns):
        df["gross_profit"] = df["net_sales"] - df["net_cogs"]

    # Date helpers
    if "ordered_on" in df.columns:
        df["year"] = df["ordered_on"].dt.year
        df["month_num"] = df["ordered_on"].dt.month
        df["year_month"] = df["ordered_on"].dt.to_period("M").dt.to_timestamp()
        df["month_label"] = df["ordered_on"].dt.strftime("%b %Y")

    return df


def _run_reconciliation(bundle: DataBundle) -> dict[str, dict[str, float | bool | str]]:
    """Reconcile computed totals from completed sales lines against pre-aggregated CSVs."""
    checks: dict[str, dict[str, float | bool | str]] = {}
    c = bundle.completed_lines
    if c.empty or not {"net_sales", "gross_profit", "quantity", "order_id"}.issubset(c.columns):
        return checks

    calc_sales = float(c["net_sales"].sum())
    calc_profit = float(c["gross_profit"].sum())
    calc_orders = int(c["order_id"].nunique())
    calc_units = int(c["quantity"].sum())

    summary_map = {
        "product_performance.csv": bundle.product_performance,
        "category_performance.csv": bundle.category_performance,
        "store_performance.csv": bundle.store_performance,
        "channel_performance.csv": bundle.channel_performance,
        "monthly_sales_trend.csv": bundle.monthly_sales_trend,
    }

    for name, ref_df in summary_map.items():
        if ref_df.empty:
            continue
        diffs: list[str] = []
        ok = True
        if "net_sales" in ref_df.columns:
            ref_sales = float(ref_df["net_sales"].sum())
            if abs(calc_sales - ref_sales) > 0.05:
                ok = False
                diffs.append(f"net_sales diff {calc_sales - ref_sales:+.2f}")
        if "gross_profit" in ref_df.columns:
            ref_profit = float(ref_df["gross_profit"].sum())
            if abs(calc_profit - ref_profit) > 0.05:
                ok = False
                diffs.append(f"gross_profit diff {calc_profit - ref_profit:+.2f}")
        if "orders" in ref_df.columns:
            ref_orders = int(ref_df["orders"].sum())
            if calc_orders != ref_orders:
                ok = False
                diffs.append(f"orders diff {calc_orders - ref_orders:+d}")
        if "units_sold" in ref_df.columns:
            ref_units = int(ref_df["units_sold"].sum())
            if calc_units != ref_units:
                ok = False
                diffs.append(f"units diff {calc_units - ref_units:+d}")

        checks[name] = {
            "matched": ok,
            "note": "Exact match" if ok else "; ".join(diffs),
        }

    return checks


@st.cache_data(show_spinner=False)
def load_retailpulse_data() -> DataBundle:
    """Load, validate, enrich, and reconcile all Stage 1 RetailPulse datasets."""
    validations: dict[str, ValidationResult] = {}

    sales_raw, v_sales = _read_and_validate(
        key="transactions_enriched",
        dataset_label="transformed_retail_dataset.csv",
        required_columns=[
            "line_id",
            "order_id",
            "product_id",
            "store_id",
            "ordered_on",
            "status",
            "quantity",
            "unit_price_usd",
            "discount_usd",
            "returned_qty",
            "refund_usd",
        ],
        numeric_columns=[
            "quantity",
            "unit_price_usd",
            "unit_cost_usd",
            "discount_usd",
            "returned_qty",
            "refund_usd",
        ],
        date_columns=["ordered_on"],
        allow_null_columns=["promo_id"],
    )
    validations["transactions_enriched"] = v_sales

    products_df, v_products = _read_and_validate(
        key="products",
        dataset_label="products_clean.csv",
        required_columns=["product_id", "category"],
        numeric_columns=["unit_cost_usd", "unit_list_price_usd"],
    )
    validations["products"] = v_products

    stores_df, v_stores = _read_and_validate(
        key="stores",
        dataset_label="stores_clean.csv",
        required_columns=["store_id", "region"],
    )
    validations["stores"] = v_stores

    prod_perf_df, v_prod_perf = _read_and_validate(
        key="product_performance",
        dataset_label="product_performance.csv",
        required_columns=["product_id", "units_sold", "net_sales"],
        numeric_columns=["units_sold", "gross_sales", "net_sales", "net_cogs", "gross_profit", "gross_margin_pct"],
    )
    validations["product_performance"] = v_prod_perf

    cat_perf_df, v_cat_perf = _read_and_validate(
        key="category_performance",
        dataset_label="category_performance.csv",
        required_columns=["category", "units_sold", "net_sales"],
        numeric_columns=["units_sold", "net_sales", "net_cogs", "gross_profit", "gross_margin_pct"],
    )
    validations["category_performance"] = v_cat_perf

    monthly_df, v_monthly = _read_and_validate(
        key="monthly_sales_trend",
        dataset_label="monthly_sales_trend.csv",
        required_columns=["ordered_on", "orders", "net_sales"],
        numeric_columns=["orders", "net_sales", "gross_profit"],
        date_columns=["ordered_on"],
    )
    validations["monthly_sales_trend"] = v_monthly

    store_perf_df, v_store_perf = _read_and_validate(
        key="store_performance",
        dataset_label="store_performance.csv",
        required_columns=["store_id", "orders", "units_sold", "net_sales"],
        numeric_columns=["orders", "units_sold", "net_sales", "gross_profit", "gross_margin_pct"],
    )
    validations["store_performance"] = v_store_perf

    channel_perf_df, v_channel_perf = _read_and_validate(
        key="channel_performance",
        dataset_label="channel_performance.csv",
        required_columns=["channel", "orders", "units_sold", "net_sales"],
        numeric_columns=["orders", "units_sold", "net_sales", "gross_profit"],
    )
    validations["channel_performance"] = v_channel_perf

    # Stage 2 datasets (optional per page; missing one never crashes other modules)
    calendar_df, v_calendar = _read_and_validate(
        key="calendar",
        dataset_label="calendar_clean.csv",
        required_columns=["date", "year", "month", "week_of_year"],
        numeric_columns=["year", "month", "week_of_year"],
        date_columns=["date"],
    )
    validations["calendar"] = v_calendar

    promotions_df, v_promotions = _read_and_validate(
        key="promotions",
        dataset_label="promotions_clean.csv",
        required_columns=["promo_id", "start_on", "end_on"],
        date_columns=["start_on", "end_on"],
    )
    validations["promotions"] = v_promotions

    basket_rules_df, v_basket_rules = _read_and_validate(
        key="basket_rules",
        dataset_label="python_basket_association_rules.csv",
        required_columns=["antecedents", "consequents", "support_pct", "confidence_pct", "lift"],
        numeric_columns=["support_pct", "confidence_pct", "lift"],
    )
    validations["basket_rules"] = v_basket_rules

    basket_pair_rules_df, v_basket_pairs = _read_and_validate(
        key="basket_pair_rules",
        dataset_label="basket_analysis_rules.csv",
        required_columns=["antecedent", "consequent", "support_percent", "confidence_percent", "lift"],
        numeric_columns=["pair_count", "support_percent", "confidence_percent", "lift"],
    )
    validations["basket_pair_rules"] = v_basket_pairs

    basket_size_df, v_basket_size = _read_and_validate(
        key="basket_size_by_segment",
        dataset_label="basket_size_by_segment.csv",
        required_columns=["segment", "total_orders"],
        numeric_columns=[
            "total_orders",
            "average_basket_size",
            "min_products",
            "max_products",
            "avg_distinct_products_per_order",
            "min_basket_size",
            "max_basket_size",
        ],
    )
    # Harmonize column names across SQL export (04_Basket_Analysis) and Python export (05_Dashboard)
    # without modifying either source CSV on disk.
    if not basket_size_df.empty:
        basket_alias_map = {
            "avg_distinct_products_per_order": "average_basket_size",
            "min_basket_size": "min_products",
            "max_basket_size": "max_products",
        }
        rename_needed = {
            src: dst for src, dst in basket_alias_map.items()
            if src in basket_size_df.columns and dst not in basket_size_df.columns
        }
        if rename_needed:
            basket_size_df = basket_size_df.rename(columns=rename_needed)
        if "average_basket_size" not in basket_size_df.columns:
            v_basket_size.is_valid = False
            v_basket_size.missing_columns.append("average_basket_size")
            v_basket_size.errors.append(
                "Missing average basket size column ('average_basket_size' or 'avg_distinct_products_per_order')."
            )
    validations["basket_size_by_segment"] = v_basket_size

    # Enrich sales dataset if core columns loaded
    enriched = _enrich_sales_lines(sales_raw, products_df, stores_df) if v_sales.is_valid else pd.DataFrame()

    if not enriched.empty and "status" in enriched.columns:
        status_lower = enriched["status"].astype("string").str.lower()
        completed = enriched[status_lower == "completed"].copy()
        cancelled = enriched[status_lower == "cancelled"].copy()
        cancelled_orders = int(cancelled["order_id"].nunique()) if "order_id" in cancelled.columns else 0
        cancelled_lines = len(cancelled)
        total_orders = int(enriched["order_id"].nunique()) if "order_id" in enriched.columns else 0
    else:
        completed = enriched.copy()
        cancelled_orders = 0
        cancelled_lines = 0
        total_orders = int(enriched["order_id"].nunique()) if "order_id" in enriched.columns else 0

    bundle = DataBundle(
        sales_lines=enriched,
        completed_lines=completed,
        products=products_df,
        stores=stores_df,
        calendar=calendar_df,
        promotions=promotions_df,
        basket_rules=basket_rules_df,
        basket_pair_rules=basket_pair_rules_df,
        basket_size_by_segment=basket_size_df,
        product_performance=prod_perf_df,
        category_performance=cat_perf_df,
        monthly_sales_trend=monthly_df,
        store_performance=store_perf_df,
        channel_performance=channel_perf_df,
        validations=validations,
        has_profit_data="gross_profit" in completed.columns and completed["gross_profit"].notna().any(),
        has_category_data="category_label" in completed.columns and completed["category_label"].notna().any(),
        has_store_data="store_id" in completed.columns and completed["store_id"].notna().any(),
        has_channel_data="channel" in completed.columns and completed["channel"].notna().any(),
        has_product_names="product_name" in completed.columns and completed["product_name"].notna().any(),
        cancelled_order_count=cancelled_orders,
        cancelled_line_count=cancelled_lines,
        total_order_count=total_orders,
    )

    bundle.reconciliation = _run_reconciliation(bundle)
    return bundle
