"""Stage 2 analytical calculation engine for RetailPulse.

Covers:
  - Market Basket rule normalization, filtering, cross-sell lookup, and basket size distribution.
  - Seasonal & temporal aggregations (monthly, weekday, quarterly, category-seasonal, MoM, YoY).
  - Promotion effectiveness & discount vs. profitability analytics (confirmed promo_id linkage).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTH_NAMES = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}


def build_sku_label_map(products_df: pd.DataFrame) -> dict[str, str]:
    """Map SKU IDs to readable labels using real catalog metadata only.

    Note: `products_clean.csv` has no product_name column, so SKUs are shown as
    `P01 (Grocery)` instead of fabricating product names.
    """
    mapping: dict[str, str] = {}
    if products_df.empty or "product_id" not in products_df.columns:
        return mapping
    for _, row in products_df.iterrows():
        pid = str(row["product_id"]).strip()
        if "product_name" in products_df.columns and pd.notna(row.get("product_name")):
            name = str(row["product_name"]).strip()
            mapping[pid] = f"{name} ({pid})"
        elif "category" in products_df.columns and pd.notna(row.get("category")):
            cat = str(row["category"]).strip().title()
            mapping[pid] = f"{pid} ({cat})"
        else:
            mapping[pid] = pid
    return mapping


def _format_itemset(raw: Any, sku_map: dict[str, str]) -> str:
    tokens = [t.strip() for t in str(raw).split(",") if t.strip()]
    return " + ".join(sku_map.get(t, t) for t in tokens)


def _itemset_tokens(raw: Any) -> list[str]:
    return [t.strip() for t in str(raw).split(",") if t.strip()]


# ============================================================================
# MARKET BASKET HELPERS
# ============================================================================

def normalize_basket_rules(
    apriori_df: pd.DataFrame,
    pair_df: pd.DataFrame,
    sku_map: dict[str, str],
    source: str = "apriori",
) -> pd.DataFrame:
    """Return a normalized association rules DataFrame with unified column names."""
    if source == "pairs":
        if pair_df.empty:
            return pd.DataFrame()
        df = pair_df.copy()
        out = pd.DataFrame({
            "antecedents": df["antecedent"].astype(str).str.strip(),
            "consequents": df["consequent"].astype(str).str.strip(),
            "support_pct": pd.to_numeric(df["support_percent"], errors="coerce"),
            "confidence_pct": pd.to_numeric(df["confidence_percent"], errors="coerce"),
            "lift": pd.to_numeric(df["lift"], errors="coerce"),
        })
        if "pair_count" in df.columns:
            out["pair_count"] = pd.to_numeric(df["pair_count"], errors="coerce").fillna(0).astype(int)
    else:
        if apriori_df.empty:
            return pd.DataFrame()
        df = apriori_df.copy()
        out = pd.DataFrame({
            "antecedents": df["antecedents"].astype(str).str.strip(),
            "consequents": df["consequents"].astype(str).str.strip(),
            "support_pct": pd.to_numeric(df["support_pct"], errors="coerce"),
            "confidence_pct": pd.to_numeric(df["confidence_pct"], errors="coerce"),
            "lift": pd.to_numeric(df["lift"], errors="coerce"),
        })

    out = out.dropna(subset=["support_pct", "confidence_pct", "lift"]).copy()
    out["antecedent_label"] = out["antecedents"].map(lambda x: _format_itemset(x, sku_map))
    out["consequent_label"] = out["consequents"].map(lambda x: _format_itemset(x, sku_map))
    out["rule_label"] = out["antecedents"] + " → " + out["consequents"]
    out["rule_readable"] = out["antecedent_label"] + " → " + out["consequent_label"]
    out["antecedent_tokens"] = out["antecedents"].map(_itemset_tokens)
    out["consequent_tokens"] = out["consequents"].map(_itemset_tokens)
    return out.sort_values(["lift", "confidence_pct", "support_pct"], ascending=False).reset_index(drop=True)


def filter_basket_rules(
    rules_df: pd.DataFrame,
    min_support: float = 0.0,
    min_confidence: float = 0.0,
    min_lift: float = 0.0,
    search_text: str = "",
) -> pd.DataFrame:
    """Filter association rules by metric thresholds and SKU/category text search."""
    if rules_df.empty:
        return rules_df.copy()
    mask = (
        (rules_df["support_pct"] >= min_support)
        & (rules_df["confidence_pct"] >= min_confidence)
        & (rules_df["lift"] >= min_lift)
    )
    filtered = rules_df[mask].copy()
    q = search_text.strip().lower()
    if q:
        haystack = (
            filtered["antecedents"].astype(str)
            + " "
            + filtered["consequents"].astype(str)
            + " "
            + filtered["rule_readable"].astype(str)
        ).str.lower()
        filtered = filtered[haystack.str.contains(q, regex=False, na=False)]
    return filtered.reset_index(drop=True)


def get_cross_sell_recommendations(
    rules_df: pd.DataFrame,
    selected_sku: str,
) -> pd.DataFrame:
    """Find rules where `selected_sku` appears in antecedents and return consequent recs."""
    if rules_df.empty or not selected_sku:
        return pd.DataFrame()
    matches = rules_df[
        rules_df["antecedent_tokens"].map(lambda toks: selected_sku in toks)
    ].copy()
    if matches.empty:
        return pd.DataFrame()

    # Keep strongest recommendation per unique consequent set
    matches = matches.sort_values(["lift", "confidence_pct", "support_pct"], ascending=False)
    matches["is_exact_single"] = matches["antecedent_tokens"].map(lambda t: len(t) == 1 and t[0] == selected_sku)
    return matches.reset_index(drop=True)


def compute_basket_size_distribution(completed_df: pd.DataFrame) -> pd.DataFrame:
    """Compute distinct unreturned (kept) SKUs per completed order by segment.

    Matches `05_Dashboard/basket_size_by_segment.csv` exactly:
      - loyal: avg 3.22 (70 orders x 3 SKUs, 20 orders x 4 SKUs)
      - regular: avg 2.99 (18 orders x 2 SKUs, 61 orders x 3 SKUs, 17 orders x 4 SKUs)
    """
    if completed_df.empty or not {"order_id", "segment", "product_id", "quantity", "returned_qty"}.issubset(completed_df.columns):
        return pd.DataFrame()

    kept = completed_df[(completed_df["quantity"] - completed_df["returned_qty"]) > 0].copy()
    if kept.empty:
        return pd.DataFrame()

    per_order = (
        kept.groupby(["order_id", "segment"], as_index=False)["product_id"]
        .nunique()
        .rename(columns={"product_id": "distinct_skus"})
    )
    per_order["segment_label"] = per_order["segment"].astype(str).str.strip().str.title()
    dist = (
        per_order.groupby(["segment_label", "distinct_skus"], as_index=False)["order_id"]
        .count()
        .rename(columns={"order_id": "order_count"})
    )
    return dist.sort_values(["distinct_skus", "segment_label"]).reset_index(drop=True)


# ============================================================================
# SEASONAL & TEMPORAL HELPERS
# ============================================================================

def compute_temporal_kpis(
    df: pd.DataFrame,
    calendar_df: pd.DataFrame,
) -> dict[str, Any]:
    """Compute temporal KPIs with accurate calendar-day vs. active-order-day denominators."""
    if df.empty or "ordered_on" not in df.columns:
        return {
            "total_sales": 0.0,
            "best_month_label": "N/A",
            "best_month_sales": float("nan"),
            "best_weekday": "N/A",
            "best_weekday_sales": float("nan"),
            "avg_daily_calendar_rev": float("nan"),
            "avg_daily_active_rev": float("nan"),
            "calendar_days": 0,
            "active_order_days": 0,
            "best_quarter_label": "N/A",
            "best_quarter_sales": float("nan"),
        }

    total_sales = float(df["net_sales"].sum()) if "net_sales" in df.columns else 0.0
    active_days = int(df["ordered_on"].dt.date.nunique())

    # Determine calendar days within the active filtered date bounds
    min_dt = df["ordered_on"].min()
    max_dt = df["ordered_on"].max()
    cal_days = 0
    if not calendar_df.empty and "date" in calendar_df.columns:
        cal_in_range = calendar_df[(calendar_df["date"] >= min_dt) & (calendar_df["date"] <= max_dt)]
        cal_days = int(cal_in_range["date"].dt.date.nunique())
    if cal_days == 0 and pd.notna(min_dt) and pd.notna(max_dt):
        cal_days = max(1, (max_dt.date() - min_dt.date()).days + 1)

    # Best month (year-month instance)
    ym = df.groupby(["year_month", "month_label"], as_index=False)["net_sales"].sum()
    best_m = ym.loc[ym["net_sales"].idxmax()]

    # Best weekday
    wd = df.assign(weekday=df["ordered_on"].dt.day_name()).groupby("weekday", as_index=False)["net_sales"].sum()
    best_w = wd.loc[wd["net_sales"].idxmax()]

    # Best quarter
    q_df = df.assign(
        quarter_label=df["ordered_on"].dt.year.astype(str) + " Q" + df["ordered_on"].dt.quarter.astype(str)
    ).groupby("quarter_label", as_index=False)["net_sales"].sum()
    best_q = q_df.loc[q_df["net_sales"].idxmax()]

    return {
        "total_sales": total_sales,
        "best_month_label": str(best_m["month_label"]),
        "best_month_sales": float(best_m["net_sales"]),
        "best_weekday": str(best_w["weekday"]),
        "best_weekday_sales": float(best_w["net_sales"]),
        "avg_daily_calendar_rev": total_sales / cal_days if cal_days > 0 else float("nan"),
        "avg_daily_active_rev": total_sales / active_days if active_days > 0 else float("nan"),
        "calendar_days": cal_days,
        "active_order_days": active_days,
        "best_quarter_label": str(best_q["quarter_label"]),
        "best_quarter_sales": float(best_q["net_sales"]),
    }


def compute_monthly_with_mom(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly performance with Month-over-Month revenue/order deltas."""
    if df.empty or "year_month" not in df.columns:
        return pd.DataFrame()

    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "net_sales": ("net_sales", "sum"),
        "gross_sales": ("gross_sales", "sum"),
    }
    has_profit = "gross_profit" in df.columns and df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    monthly = (
        df.groupby("year_month", as_index=False)
        .agg(**agg_spec)
        .sort_values("year_month")
        .reset_index(drop=True)
    )
    monthly["month_label"] = monthly["year_month"].dt.strftime("%b %Y")
    monthly["year"] = monthly["year_month"].dt.year
    monthly["month_num"] = monthly["year_month"].dt.month
    monthly["month_name"] = monthly["month_num"].map(MONTH_NAMES)
    monthly["mom_rev_pct"] = monthly["net_sales"].pct_change() * 100.0
    monthly["mom_orders_diff"] = monthly["orders"].diff()
    if has_profit:
        monthly["gross_margin_pct"] = np.where(
            monthly["net_sales"] > 0, (monthly["gross_profit"] / monthly["net_sales"]) * 100.0, np.nan
        )
    return monthly


def compute_weekday_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate revenue, profit, orders, and units in strict Mon→Sun order."""
    if df.empty or "ordered_on" not in df.columns:
        return pd.DataFrame()

    temp = df.copy()
    temp["weekday"] = temp["ordered_on"].dt.day_name()
    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "net_sales": ("net_sales", "sum"),
    }
    has_profit = "gross_profit" in temp.columns and temp["gross_profit"].notna().any()
    if has_profit:
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    wd = temp.groupby("weekday", as_index=False).agg(**agg_spec)
    wd["weekday"] = pd.Categorical(wd["weekday"], categories=WEEKDAY_ORDER, ordered=True)
    wd = wd.sort_values("weekday").reset_index(drop=True)
    wd["weekday"] = wd["weekday"].astype(str)
    wd["aov"] = np.where(wd["orders"] > 0, wd["net_sales"] / wd["orders"], np.nan)
    total_rev = float(wd["net_sales"].sum())
    wd["revenue_share_pct"] = np.where(total_rev > 0, (wd["net_sales"] / total_rev) * 100.0, 0.0)
    return wd


def compute_category_monthly_seasonality(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate net revenue by calendar month (Jan–Dec) and category."""
    if df.empty or not {"category_label", "ordered_on", "net_sales"}.issubset(df.columns):
        return pd.DataFrame()

    temp = df.copy()
    temp["month_num"] = temp["ordered_on"].dt.month
    temp["month_name"] = temp["month_num"].map(MONTH_NAMES)
    cat_m = temp.groupby(["month_num", "month_name", "category_label"], as_index=False).agg(
        net_sales=("net_sales", "sum"),
        units_sold=("quantity", "sum"),
        orders=("order_id", "nunique"),
    )
    return cat_m.sort_values(["month_num", "category_label"]).reset_index(drop=True)


def compute_quarterly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate performance by Year-Quarter."""
    if df.empty or "ordered_on" not in df.columns:
        return pd.DataFrame()

    temp = df.copy()
    temp["year"] = temp["ordered_on"].dt.year
    temp["quarter"] = temp["ordered_on"].dt.quarter
    temp["quarter_label"] = temp["year"].astype(str) + " Q" + temp["quarter"].astype(str)
    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "units_sold": ("quantity", "sum"),
        "net_sales": ("net_sales", "sum"),
    }
    if "gross_profit" in temp.columns and temp["gross_profit"].notna().any():
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    q = temp.groupby(["year", "quarter", "quarter_label"], as_index=False).agg(**agg_spec)
    return q.sort_values(["year", "quarter"]).reset_index(drop=True)


def compute_yoy_monthly_pivot(df: pd.DataFrame) -> pd.DataFrame:
    """Return monthly net sales pivoted by year when >=2 years exist in filtered data."""
    if df.empty or "ordered_on" not in df.columns:
        return pd.DataFrame()
    temp = df.copy()
    temp["year"] = temp["ordered_on"].dt.year
    temp["month_num"] = temp["ordered_on"].dt.month
    if temp["year"].nunique() < 2:
        return pd.DataFrame()

    ym = temp.groupby(["month_num", "year"], as_index=False).agg(net_sales=("net_sales", "sum"))
    ym["month_name"] = ym["month_num"].map(MONTH_NAMES)
    return ym.sort_values(["month_num", "year"]).reset_index(drop=True)


# ============================================================================
# PROMOTION EFFECTIVENESS HELPERS
# ============================================================================

def compute_promo_flag_df(df: pd.DataFrame) -> pd.DataFrame:
    """Attach clean promo status and line-level discount percentage."""
    if df.empty:
        return df.copy()
    out = df.copy()
    if "promo_id" in out.columns:
        out["promo_clean"] = out["promo_id"].astype("string").str.strip().replace({"": pd.NA, "nan": pd.NA})
        out["is_promo"] = out["promo_clean"].notna()
        out["promo_group"] = np.where(
            out["is_promo"],
            "Promo: " + out["promo_clean"].fillna("Unknown").astype(str),
            "Ordinary Baseline",
        )
    else:
        out["promo_clean"] = pd.NA
        out["is_promo"] = False
        out["promo_group"] = "Ordinary Baseline"

    if {"discount_usd", "gross_sales"}.issubset(out.columns):
        out["discount_pct"] = np.where(
            out["gross_sales"] > 0,
            (out["discount_usd"] / out["gross_sales"]) * 100.0,
            np.nan,
        )
    else:
        out["discount_pct"] = np.nan
    return out


def compute_promo_summary_table(
    promo_df: pd.DataFrame,
    promotions_meta: pd.DataFrame,
) -> pd.DataFrame:
    """Build promotion performance table reconciling catalog rows with redeemed transactions."""
    if promotions_meta.empty:
        return pd.DataFrame()

    rows: list[dict[str, Any]] = []
    for _, meta in promotions_meta.iterrows():
        pid = str(meta["promo_id"]).strip()
        start_dt = pd.to_datetime(meta.get("start_on"), errors="coerce")
        end_dt = pd.to_datetime(meta.get("end_on"), errors="coerce")
        scope = str(meta.get("scope", "Unspecified")) if pd.notna(meta.get("scope")) else "Unspecified"
        desc = str(meta.get("description", "")) if pd.notna(meta.get("description")) else ""

        linked = promo_df[promo_df["promo_clean"].astype(str) == pid] if (not promo_df.empty and "promo_clean" in promo_df.columns) else pd.DataFrame()
        if not promo_df.empty and "ordered_on" in promo_df.columns and pd.notna(start_dt) and pd.notna(end_dt):
            window_df = promo_df[(promo_df["ordered_on"] >= start_dt) & (promo_df["ordered_on"] <= end_dt)]
        else:
            window_df = pd.DataFrame()

        gross_s = float(linked["gross_sales"].sum()) if not linked.empty else 0.0
        disc_s = float(linked["discount_usd"].sum()) if not linked.empty else 0.0
        refund_s = float(linked["refund_usd"].sum()) if not linked.empty else 0.0
        net_s = float(linked["net_sales"].sum()) if not linked.empty else 0.0
        has_profit = not linked.empty and "gross_profit" in linked.columns and linked["gross_profit"].notna().any()
        cogs_s = float(linked["net_cogs"].sum()) if has_profit else float("nan")
        profit_s = float(linked["gross_profit"].sum()) if has_profit else float("nan")
        margin_pct = (profit_s / net_s * 100.0) if (has_profit and net_s > 0) else float("nan")
        avg_disc_pct = (disc_s / gross_s * 100.0) if gross_s > 0 else float("nan")

        period_str = (
            f"{start_dt.strftime('%b %d, %Y')} – {end_dt.strftime('%b %d, %Y')}"
            if (pd.notna(start_dt) and pd.notna(end_dt))
            else "Unspecified"
        )
        rows.append({
            "promo_id": pid,
            "period": period_str,
            "scope": scope,
            "description": desc,
            "linked_orders": int(linked["order_id"].nunique()) if not linked.empty else 0,
            "window_orders": int(window_df["order_id"].nunique()) if not window_df.empty else 0,
            "units_sold": int(linked["quantity"].sum()) if not linked.empty else 0,
            "gross_sales": gross_s,
            "discount_usd": disc_s,
            "avg_discount_pct": avg_disc_pct,
            "refund_usd": refund_s,
            "net_sales": net_s,
            "net_cogs": cogs_s,
            "gross_profit": profit_s,
            "gross_margin_pct": margin_pct,
            "window_net_sales": float(window_df["net_sales"].sum()) if not window_df.empty else 0.0,
        })
    return pd.DataFrame(rows)


def compute_promo_group_comparison(promo_df: pd.DataFrame) -> pd.DataFrame:
    """Compare promotional transactions vs. ordinary baseline (non-promo)."""
    if promo_df.empty or "promo_group" not in promo_df.columns:
        return pd.DataFrame()

    agg_spec: dict[str, tuple[str, str]] = {
        "orders": ("order_id", "nunique"),
        "lines": ("line_id", "count"),
        "units_sold": ("quantity", "sum"),
        "gross_sales": ("gross_sales", "sum"),
        "discount_usd": ("discount_usd", "sum"),
        "refund_usd": ("refund_usd", "sum"),
        "net_sales": ("net_sales", "sum"),
    }
    has_profit = "gross_profit" in promo_df.columns and promo_df["gross_profit"].notna().any()
    if has_profit:
        agg_spec["net_cogs"] = ("net_cogs", "sum")
        agg_spec["gross_profit"] = ("gross_profit", "sum")

    grp = promo_df.groupby("promo_group", as_index=False).agg(**agg_spec)
    grp["effective_discount_pct"] = np.where(
        grp["gross_sales"] > 0, (grp["discount_usd"] / grp["gross_sales"]) * 100.0, np.nan
    )
    grp["aov"] = np.where(grp["orders"] > 0, grp["net_sales"] / grp["orders"], np.nan)
    grp["avg_units_per_order"] = np.where(grp["orders"] > 0, grp["units_sold"] / grp["orders"], np.nan)
    if has_profit:
        grp["gross_margin_pct"] = np.where(
            grp["net_sales"] > 0, (grp["gross_profit"] / grp["net_sales"]) * 100.0, np.nan
        )
    return grp.sort_values("net_sales", ascending=False).reset_index(drop=True)
