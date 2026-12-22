"""Business calculation engine for RetailPulse (decoupled from UI code).

All revenue/profit definitions reconcile strictly with existing SQL & CSV outputs
in `05_Dashboard/` on completed orders:
  - Total Revenue (Net Sales) = SUM(quantity * unit_price_usd - discount_usd - refund_usd)
  - Net COGS                  = SUM((quantity - returned_qty) * unit_cost_usd)
  - Total Profit (Gross)      = Net Sales - Net COGS
  - Units Sold                = SUM(quantity)  (gross units ordered on completed orders)
  - Returned Units            = SUM(returned_qty)
  - Total Orders              = COUNT(DISTINCT order_id)
  - Average Order Value (AOV) = Net Sales / Total Orders
  - Profit Margin (%)         = (Gross Profit / Net Sales) * 100
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _safe_div(numerator: float, denominator: float) -> float:
    if denominator is None or denominator == 0 or np.isnan(denominator):
        return float("nan")
    return float(numerator) / float(denominator)


def compute_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute core executive KPIs for the active filtered DataFrame."""
    if df.empty:
        return {
            "net_sales": 0.0,
            "gross_sales": 0.0,
            "gross_profit": float("nan"),
            "net_cogs": float("nan"),
            "total_orders": 0,
            "units_sold": 0,
            "returned_qty": 0,
            "net_units": 0,
            "discounts": 0.0,
            "refunds": 0.0,
            "aov": float("nan"),
            "profit_margin_pct": float("nan"),
            "return_rate_pct": float("nan"),
            "avg_units_per_order": float("nan"),
            "unique_skus": 0,
            "unique_customers": 0,
        }

    net_sales = float(df["net_sales"].sum()) if "net_sales" in df.columns else float("nan")
    gross_sales = float(df["gross_sales"].sum()) if "gross_sales" in df.columns else float("nan")
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    gross_profit = float(df["gross_profit"].sum()) if has_profit else float("nan")
    net_cogs = float(df["net_cogs"].sum()) if ("net_cogs" in df.columns and df["net_cogs"].notna().any()) else float("nan")

    total_orders = int(df["order_id"].nunique()) if "order_id" in df.columns else 0
    units_sold = int(df["quantity"].sum()) if "quantity" in df.columns else 0
    returned_qty = int(df["returned_qty"].sum()) if "returned_qty" in df.columns else 0
    net_units = units_sold - returned_qty
    discounts = float(df["discount_usd"].sum()) if "discount_usd" in df.columns else 0.0
    refunds = float(df["refund_usd"].sum()) if "refund_usd" in df.columns else 0.0

    aov = _safe_div(net_sales, total_orders)
    profit_margin_pct = _safe_div(gross_profit, net_sales) * 100.0 if has_profit else float("nan")
    return_rate_pct = _safe_div(returned_qty, units_sold) * 100.0 if units_sold > 0 else float("nan")
    avg_units_per_order = _safe_div(units_sold, total_orders)

    return {
        "net_sales": net_sales,
        "gross_sales": gross_sales,
        "gross_profit": gross_profit,
        "net_cogs": net_cogs,
        "total_orders": total_orders,
        "units_sold": units_sold,
        "returned_qty": returned_qty,
        "net_units": net_units,
        "discounts": discounts,
        "refunds": refunds,
        "aov": aov,
        "profit_margin_pct": profit_margin_pct,
        "return_rate_pct": return_rate_pct,
        "avg_units_per_order": avg_units_per_order,
        "unique_skus": int(df["product_id"].nunique()) if "product_id" in df.columns else 0,
        "unique_customers": int(df["customer_id"].nunique()) if "customer_id" in df.columns else 0,
    }


def compute_yoy_comparison(df: pd.DataFrame) -> dict[str, float | None]:
    """Compute YoY delta between the latest two full/present years if both exist.

    Only returns deltas when the filtered dataset spans at least two years with
    comparable order counts; otherwise returns None values rather than fabricating.
    """
    result: dict[str, float | None] = {
        "latest_year": None,
        "prior_year": None,
        "revenue_pct": None,
        "profit_pct": None,
        "orders_pct": None,
        "units_pct": None,
        "margin_pts": None,
        "aov_pct": None,
    }
    if df.empty or "year" not in df.columns:
        return result

    years = sorted(df["year"].dropna().astype(int).unique().tolist())
    if len(years) < 2:
        return result

    prev_y, curr_y = years[-2], years[-1]
    prev_df = df[df["year"] == prev_y]
    curr_df = df[df["year"] == curr_y]
    if prev_df.empty or curr_df.empty:
        return result

    # Only show YoY when both years have at least 6 months of activity to avoid skewed partial-period deltas
    if "month_num" not in df.columns:
        return result
    if prev_df["month_num"].nunique() < 6 or curr_df["month_num"].nunique() < 6:
        return result

    p = compute_kpis(prev_df)
    c = compute_kpis(curr_df)

    def _pct_change(curr_val: float, prev_val: float) -> float | None:
        if prev_val is None or np.isnan(prev_val) or np.isnan(curr_val) or prev_val == 0:
            return None
        return ((curr_val - prev_val) / abs(prev_val)) * 100.0

    result["latest_year"] = float(curr_y)
    result["prior_year"] = float(prev_y)
    result["revenue_pct"] = _pct_change(c["net_sales"], p["net_sales"])
    result["profit_pct"] = _pct_change(c["gross_profit"], p["gross_profit"])
    result["orders_pct"] = _pct_change(c["total_orders"], p["total_orders"])
    result["units_pct"] = _pct_change(c["units_sold"], p["units_sold"])
    result["aov_pct"] = _pct_change(c["aov"], p["aov"])
    if not (np.isnan(c["profit_margin_pct"]) or np.isnan(p["profit_margin_pct"])):
        result["margin_pts"] = c["profit_margin_pct"] - p["profit_margin_pct"]
    return result


def compute_monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly revenue, profit, orders, units, and margin."""
    if df.empty or "year_month" not in df.columns:
        return pd.DataFrame()

    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "net_sales": ("net_sales", "sum"),
        "gross_sales": ("gross_sales", "sum"),
        "discount_usd": ("discount_usd", "sum"),
        "refund_usd": ("refund_usd", "sum"),
    }
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["gross_profit"] = ("gross_profit", "sum")
        agg_spec["net_cogs"] = ("net_cogs", "sum")

    monthly = (
        df.groupby("year_month", as_index=False)
        .agg(**agg_spec)
        .sort_values("year_month")
        .reset_index(drop=True)
    )
    monthly["month_label"] = monthly["year_month"].dt.strftime("%b %Y")
    monthly["aov"] = np.where(monthly["orders"] > 0, monthly["net_sales"] / monthly["orders"], np.nan)
    if has_profit:
        monthly["gross_margin_pct"] = np.where(
            monthly["net_sales"] > 0,
            (monthly["gross_profit"] / monthly["net_sales"]) * 100.0,
            np.nan,
        )
    return monthly


def compute_product_table(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate SKU/product-level performance table with contribution metrics."""
    if df.empty or "product_id" not in df.columns:
        return pd.DataFrame()

    group_cols = ["product_id"]
    if "category_label" in df.columns:
        group_cols.append("category_label")
    if "product_name" in df.columns:
        group_cols.append("product_name")

    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "returned_qty": ("returned_qty", "sum"),
        "gross_sales": ("gross_sales", "sum"),
        "discount_usd": ("discount_usd", "sum"),
        "refund_usd": ("refund_usd", "sum"),
        "net_sales": ("net_sales", "sum"),
        "unit_list_price": ("unit_price_usd", "mean"),
    }
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["net_cogs"] = ("net_cogs", "sum")
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    prod = df.groupby(group_cols, as_index=False).agg(**agg_spec)
    prod["net_units"] = prod["units_sold"] - prod["returned_qty"]
    # Average selling price (net realized revenue per unit sold, or gross price per unit if net_units==0)
    prod["avg_selling_price"] = np.where(
        prod["net_units"] > 0,
        prod["net_sales"] / prod["net_units"],
        np.where(prod["units_sold"] > 0, prod["gross_sales"] / prod["units_sold"], np.nan),
    )
    prod["return_rate_pct"] = np.where(
        prod["units_sold"] > 0,
        (prod["returned_qty"] / prod["units_sold"]) * 100.0,
        0.0,
    )

    total_rev = float(prod["net_sales"].sum())
    prod["revenue_share_pct"] = np.where(total_rev > 0, (prod["net_sales"] / total_rev) * 100.0, 0.0)

    if has_profit:
        prod["gross_margin_pct"] = np.where(
            prod["net_sales"] > 0,
            (prod["gross_profit"] / prod["net_sales"]) * 100.0,
            np.nan,
        )
        total_profit = float(prod["gross_profit"].sum())
        prod["profit_share_pct"] = np.where(
            total_profit > 0,
            (prod["gross_profit"] / total_profit) * 100.0,
            0.0,
        )

    prod = prod.sort_values("net_sales", ascending=False).reset_index(drop=True)
    prod["cumulative_share_pct"] = prod["revenue_share_pct"].cumsum()
    prod["rank"] = np.arange(1, len(prod) + 1)
    return prod


def compute_category_table(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate category-level sales, profitability, product count, and share."""
    if df.empty or "category_label" not in df.columns:
        return pd.DataFrame()

    agg_spec: dict[str, tuple[str, str]] = {
        "product_count": ("product_id", "nunique"),
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "returned_qty": ("returned_qty", "sum"),
        "gross_sales": ("gross_sales", "sum"),
        "discount_usd": ("discount_usd", "sum"),
        "refund_usd": ("refund_usd", "sum"),
        "net_sales": ("net_sales", "sum"),
    }
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["net_cogs"] = ("net_cogs", "sum")
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    cat = df.groupby("category_label", as_index=False).agg(**agg_spec)
    total_rev = float(cat["net_sales"].sum())
    cat["revenue_share_pct"] = np.where(total_rev > 0, (cat["net_sales"] / total_rev) * 100.0, 0.0)
    cat["avg_revenue_per_sku"] = np.where(
        cat["product_count"] > 0,
        cat["net_sales"] / cat["product_count"],
        np.nan,
    )
    cat["return_rate_pct"] = np.where(
        cat["units_sold"] > 0,
        (cat["returned_qty"] / cat["units_sold"]) * 100.0,
        0.0,
    )

    if has_profit:
        cat["gross_margin_pct"] = np.where(
            cat["net_sales"] > 0,
            (cat["gross_profit"] / cat["net_sales"]) * 100.0,
            np.nan,
        )
        total_profit = float(cat["gross_profit"].sum())
        cat["profit_share_pct"] = np.where(
            total_profit > 0,
            (cat["gross_profit"] / total_profit) * 100.0,
            0.0,
        )

    return cat.sort_values("net_sales", ascending=False).reset_index(drop=True)


def compute_store_table(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate store-level performance metrics."""
    if df.empty or "store_id" not in df.columns:
        return pd.DataFrame()

    group_col = "store_label" if "store_label" in df.columns else "store_id"
    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "net_sales": ("net_sales", "sum"),
        "gross_sales": ("gross_sales", "sum"),
    }
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    store = df.groupby(group_col, as_index=False).agg(**agg_spec).rename(columns={group_col: "store"})
    total_rev = float(store["net_sales"].sum())
    store["revenue_share_pct"] = np.where(total_rev > 0, (store["net_sales"] / total_rev) * 100.0, 0.0)
    store["aov"] = np.where(store["orders"] > 0, store["net_sales"] / store["orders"], np.nan)
    if has_profit:
        store["gross_margin_pct"] = np.where(
            store["net_sales"] > 0,
            (store["gross_profit"] / store["net_sales"]) * 100.0,
            np.nan,
        )
    return store.sort_values("net_sales", ascending=False).reset_index(drop=True)


def compute_channel_table(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate channel-level performance metrics."""
    if df.empty or "channel" not in df.columns:
        return pd.DataFrame()

    group_col = "channel_label" if "channel_label" in df.columns else "channel"
    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "net_sales": ("net_sales", "sum"),
    }
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    chan = df.groupby(group_col, as_index=False).agg(**agg_spec).rename(columns={group_col: "channel"})
    total_rev = float(chan["net_sales"].sum())
    total_orders = int(chan["orders"].sum())
    chan["revenue_share_pct"] = np.where(total_rev > 0, (chan["net_sales"] / total_rev) * 100.0, 0.0)
    chan["order_share_pct"] = np.where(total_orders > 0, (chan["orders"] / total_orders) * 100.0, 0.0)
    chan["aov"] = np.where(chan["orders"] > 0, chan["net_sales"] / chan["orders"], np.nan)
    if has_profit:
        chan["gross_margin_pct"] = np.where(
            chan["net_sales"] > 0,
            (chan["gross_profit"] / chan["net_sales"]) * 100.0,
            np.nan,
        )
    return chan.sort_values("net_sales", ascending=False).reset_index(drop=True)


def compute_category_product_mix(df: pd.DataFrame) -> pd.DataFrame:
    """Compute SKU revenue contribution within each category."""
    if df.empty or not {"category_label", "product_id", "net_sales", "quantity"}.issubset(df.columns):
        return pd.DataFrame()

    agg_spec: dict[str, tuple[str, str]] = {
        "units_sold": ("quantity", "sum"),
        "net_sales": ("net_sales", "sum"),
    }
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    mix = df.groupby(["category_label", "product_id"], as_index=False).agg(**agg_spec)
    cat_totals = mix.groupby("category_label")["net_sales"].transform("sum")
    mix["share_within_category_pct"] = np.where(cat_totals > 0, (mix["net_sales"] / cat_totals) * 100.0, 0.0)
    if has_profit:
        mix["gross_margin_pct"] = np.where(
            mix["net_sales"] > 0,
            (mix["gross_profit"] / mix["net_sales"]) * 100.0,
            np.nan,
        )
    return mix.sort_values(["category_label", "net_sales"], ascending=[True, False]).reset_index(drop=True)
