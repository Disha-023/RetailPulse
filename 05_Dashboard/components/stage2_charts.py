"""Stage 2 Plotly chart builders styled consistently with RetailPulse."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from components.charts import (
    AMBER,
    CATEGORY_COLORS,
    EMERALD,
    FONT_FAMILY,
    GRID_COLOR,
    PRIMARY,
    PRIMARY_SOFT,
    ROSE,
    SECONDARY,
    SLATE,
    _apply_base_layout,
)


# ============================================================================
# MARKET BASKET CHARTS
# ============================================================================

def chart_top_rules_bar(
    rules_df: pd.DataFrame,
    metric_col: str,
    metric_label: str,
    bar_color: str = PRIMARY,
    top_n: int = 10,
    is_pct: bool = False,
    height: int = 350,
) -> go.Figure:
    """Horizontal bar chart of top association rules by lift or confidence."""
    fig = go.Figure()
    if rules_df.empty or metric_col not in rules_df.columns:
        return _apply_base_layout(fig, height=height, show_legend=False)

    subset = rules_df.sort_values([metric_col, "support_pct"], ascending=[False, False]).head(top_n).copy()
    subset = subset.iloc[::-1]

    text_vals = [f"{v:.1f}%" if is_pct else f"{v:.2f}x" for v in subset[metric_col]]
    fmt_x = "%{x:.1f}%" if is_pct else "%{x:.2f}x"

    fig.add_trace(
        go.Bar(
            x=subset[metric_col],
            y=subset["rule_label"],
            orientation="h",
            marker_color=bar_color,
            marker_cornerradius=5,
            text=text_vals,
            textposition="outside",
            textfont=dict(size=10.5, color="#334155"),
            customdata=list(zip(subset["rule_readable"], subset["support_pct"], subset["confidence_pct"], subset["lift"])),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                f"{metric_label}: {fmt_x}<br>"
                "Support: %{customdata[1]:.2f}%<br>"
                "Confidence: %{customdata[2]:.2f}%<br>"
                "Lift: %{customdata[3]:.2f}x"
                "<extra></extra>"
            ),
        )
    )

    max_x = float(subset[metric_col].max()) if not subset.empty else 1.0
    fig = _apply_base_layout(fig, height=height, show_legend=False, margin=dict(l=12, r=46, t=12, b=28))
    fig.update_xaxes(
        title_text=metric_label,
        ticksuffix="%" if is_pct else "x",
        range=[0, max(max_x * 1.24, 1.0)],
        showgrid=True,
        gridcolor=GRID_COLOR,
    )
    fig.update_yaxes(showgrid=False, title_text="", tickfont=dict(size=10.5, color="#334155"))
    return fig


def chart_support_confidence_scatter(rules_df: pd.DataFrame, height: int = 360) -> go.Figure:
    """Interactive scatter plot of Support (%) vs. Confidence (%) colored by Lift."""
    fig = go.Figure()
    if rules_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    sizes = (rules_df["lift"].clip(lower=0.4) * 7.5).clip(lower=7, upper=28)

    fig.add_trace(
        go.Scatter(
            x=rules_df["support_pct"],
            y=rules_df["confidence_pct"],
            mode="markers",
            marker=dict(
                size=sizes,
                color=rules_df["lift"],
                colorscale=[[0.0, "#cbd5e1"], [0.4, "#0ea5e9"], [0.75, "#4f46e5"], [1.0, "#312e81"]],
                colorbar=dict(
                    title=dict(text="Lift", font=dict(size=11, color="#475569")),
                    thickness=12,
                    len=0.82,
                    ticksuffix="x",
                ),
                line=dict(color="#ffffff", width=1),
                opacity=0.88,
            ),
            customdata=list(zip(rules_df["rule_readable"], rules_df["lift"])),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Support: %{x:.2f}%<br>"
                "Confidence: %{y:.2f}%<br>"
                "Lift: %{customdata[1]:.2f}x"
                "<extra></extra>"
            ),
        )
    )

    fig = _apply_base_layout(fig, height=height, show_legend=False, margin=dict(l=14, r=18, t=16, b=28))
    fig.update_xaxes(title_text="Support (% of completed orders)", ticksuffix="%", showgrid=True, gridcolor=GRID_COLOR)
    fig.update_yaxes(title_text="Confidence (%)", ticksuffix="%", rangemode="tozero")
    return fig


def chart_lift_distribution(rules_df: pd.DataFrame, height: int = 360) -> go.Figure:
    """Histogram of lift values with reference line at Lift = 1.0 (independence)."""
    fig = go.Figure()
    if rules_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    fig.add_trace(
        go.Histogram(
            x=rules_df["lift"],
            nbinsx=16,
            marker_color=PRIMARY,
            marker_line=dict(color="#ffffff", width=1),
            opacity=0.88,
            hovertemplate="Lift range: %{x:.2f}x<br>Rules: %{y}<extra></extra>",
        )
    )
    fig.add_vline(
        x=1.0,
        line_dash="dash",
        line_color=ROSE,
        line_width=1.8,
        annotation_text="Lift = 1.0x (Independent)",
        annotation_position="top right",
        annotation_font=dict(size=10.5, color=ROSE),
    )
    fig = _apply_base_layout(fig, height=height, show_legend=False, margin=dict(l=14, r=18, t=28, b=28))
    fig.update_xaxes(title_text="Lift", ticksuffix="x")
    fig.update_yaxes(title_text="Number of Rules", rangemode="tozero")
    return fig


def chart_basket_size_distribution(dist_df: pd.DataFrame, height: int = 310) -> go.Figure:
    """Grouped bar chart of completed order counts by kept basket size and segment."""
    fig = go.Figure()
    if dist_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    seg_colors = {"Loyal": PRIMARY, "Regular": SECONDARY}
    for seg in sorted(dist_df["segment_label"].unique()):
        sub = dist_df[dist_df["segment_label"] == seg]
        fig.add_trace(
            go.Bar(
                name=seg,
                x=[f"{int(k)} SKUs" for k in sub["distinct_skus"]],
                y=sub["order_count"],
                marker_color=seg_colors.get(seg, SLATE),
                marker_cornerradius=6,
                text=sub["order_count"],
                textposition="outside",
                textfont=dict(size=11, color="#334155"),
                hovertemplate=(
                    f"<b>{seg} Segment</b><br>"
                    "Basket Size: %{x}<br>"
                    "Orders: %{y:,}"
                    "<extra></extra>"
                ),
            )
        )

    max_y = float(dist_df["order_count"].max()) if not dist_df.empty else 10
    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.12)
    fig.update_xaxes(title_text="Distinct Kept (Unreturned) SKUs per Order")
    fig.update_yaxes(title_text="Number of Orders", range=[0, max(max_y * 1.24, 1.0)])
    return fig


# ============================================================================
# SEASONAL & TEMPORAL CHARTS
# ============================================================================

def chart_monthly_orders_revenue(monthly_df: pd.DataFrame, height: int = 350) -> go.Figure:
    """Combined bar (Net Revenue) + line (Orders) monthly temporal chart."""
    fig = go.Figure()
    if monthly_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    fig.add_trace(
        go.Bar(
            x=monthly_df["year_month"],
            y=monthly_df["net_sales"],
            name="Net Revenue (USD)",
            marker_color=PRIMARY_SOFT,
            marker_cornerradius=5,
            customdata=monthly_df["units_sold"],
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Net Revenue: $%{y:,.2f}<br>"
                "Units Sold: %{customdata:,}"
                "<extra></extra>"
            ),
        )
    )
    if "gross_profit" in monthly_df.columns and monthly_df["gross_profit"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=monthly_df["year_month"],
                y=monthly_df["gross_profit"],
                name="Gross Profit (USD)",
                mode="lines+markers",
                line=dict(color=EMERALD, width=2.2),
                marker=dict(size=5.5, color=EMERALD, line=dict(width=1, color="#ffffff")),
                hovertemplate="<b>%{x|%b %Y}</b><br>Gross Profit: $%{y:,.2f}<extra></extra>",
            )
        )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["orders"],
            name="Orders",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#0f172a", width=1.8, dash="dot"),
            marker=dict(size=5, color="#0f172a"),
            hovertemplate="<b>%{x|%b %Y}</b><br>Orders: %{y:,}<extra></extra>",
        )
    )

    max_rev = float(monthly_df["net_sales"].max()) if not monthly_df.empty else 100
    max_ord = float(monthly_df["orders"].max()) if not monthly_df.empty else 10
    fig = _apply_base_layout(fig, height=height, show_legend=True, margin=dict(l=12, r=18, t=28, b=20))
    fig.update_layout(
        hovermode="x unified",
        yaxis2=dict(
            title=dict(text="Orders", font=dict(size=11, color="#475569")),
            overlaying="y",
            side="right",
            range=[0, max(max_ord * 1.4, 2.0)],
            showgrid=False,
            tickfont=dict(size=11, color="#475569"),
        ),
    )
    fig.update_xaxes(dtick="M2", tickformat="%b '%y", title_text="")
    fig.update_yaxes(tickprefix="$", title_text="Amount (USD)", range=[0, max(max_rev * 1.22, 1.0)])
    return fig


def chart_weekday_performance(wd_df: pd.DataFrame, metric_col: str = "net_sales", height: int = 310) -> go.Figure:
    """Bar chart of retail performance across Monday through Sunday."""
    fig = go.Figure()
    if wd_df.empty or metric_col not in wd_df.columns:
        return _apply_base_layout(fig, height=height, show_legend=False)

    is_currency = metric_col == "net_sales"
    label = "Net Revenue (USD)" if is_currency else ("Orders" if metric_col == "orders" else "Units Sold")
    max_idx = wd_df[metric_col].idxmax()
    colors = [PRIMARY if idx == max_idx else "#94a3b8" for idx in wd_df.index]
    text_vals = [f"${v:,.0f}" if is_currency else f"{int(v):,}" for v in wd_df[metric_col]]
    fmt_val = "$%{y:,.2f}" if is_currency else "%{y:,.0f}"

    fig.add_trace(
        go.Bar(
            x=wd_df["weekday"],
            y=wd_df[metric_col],
            marker_color=colors,
            marker_cornerradius=6,
            text=text_vals,
            textposition="outside",
            textfont=dict(size=10.5, color="#334155"),
            customdata=list(zip(wd_df["orders"], wd_df["units_sold"], wd_df["net_sales"])),
            hovertemplate=(
                "<b>%{x}</b><br>"
                f"{label}: {fmt_val}<br>"
                "Orders: %{customdata[0]:,}<br>"
                "Units Sold: %{customdata[1]:,}<br>"
                "Net Revenue: $%{customdata[2]:,.2f}"
                "<extra></extra>"
            ),
        )
    )
    max_y = float(wd_df[metric_col].max()) if not wd_df.empty else 10
    fig = _apply_base_layout(fig, height=height, show_legend=False)
    fig.update_yaxes(
        tickprefix="$" if is_currency else "",
        title_text=label,
        range=[0, max(max_y * 1.24, 1.0)],
    )
    fig.update_xaxes(title_text="")
    return fig


def chart_category_seasonality(cat_m_df: pd.DataFrame, height: int = 330) -> go.Figure:
    """Multi-line chart showing revenue seasonality (Jan–Dec) by category."""
    fig = go.Figure()
    if cat_m_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    for cat in sorted(cat_m_df["category_label"].unique()):
        sub = cat_m_df[cat_m_df["category_label"] == cat].sort_values("month_num")
        fig.add_trace(
            go.Scatter(
                x=sub["month_name"],
                y=sub["net_sales"],
                name=cat,
                mode="lines+markers",
                line=dict(color=CATEGORY_COLORS.get(cat, PRIMARY), width=2.4),
                marker=dict(size=6, color=CATEGORY_COLORS.get(cat, PRIMARY), line=dict(width=1.2, color="#ffffff")),
                customdata=sub["units_sold"],
                hovertemplate=(
                    f"<b>{cat} · %{{x}}</b><br>"
                    "Net Revenue: $%{y:,.2f}<br>"
                    "Units Sold: %{customdata:,}"
                    "<extra></extra>"
                ),
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(title_text="")
    fig.update_yaxes(tickprefix="$", title_text="Net Revenue (USD)", rangemode="tozero")
    return fig


def chart_yoy_comparison(yoy_df: pd.DataFrame, height: int = 330) -> go.Figure:
    """Grouped bar chart comparing monthly revenue across years."""
    fig = go.Figure()
    if yoy_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    years = sorted(yoy_df["year"].unique().tolist())
    palette = ["#94a3b8", PRIMARY, SECONDARY, EMERALD]
    for i, yr in enumerate(years):
        sub = yoy_df[yoy_df["year"] == yr].sort_values("month_num")
        color = palette[min(i, len(palette) - 1)]
        fig.add_trace(
            go.Bar(
                name=str(int(yr)),
                x=sub["month_name"],
                y=sub["net_sales"],
                marker_color=color,
                marker_cornerradius=4,
                hovertemplate=f"<b>%{{x}} {int(yr)}</b><br>Net Revenue: $%{{y:,.2f}}<extra></extra>",
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.1, hovermode="x unified")
    fig.update_xaxes(title_text="")
    fig.update_yaxes(tickprefix="$", title_text="Net Revenue (USD)", rangemode="tozero")
    return fig


def chart_quarterly_revenue(q_df: pd.DataFrame, height: int = 300) -> go.Figure:
    """Bar chart of quarterly net revenue and gross profit."""
    fig = go.Figure()
    if q_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    fig.add_trace(
        go.Bar(
            x=q_df["quarter_label"],
            y=q_df["net_sales"],
            name="Net Revenue",
            marker_color=PRIMARY,
            marker_cornerradius=5,
            text=[f"${v:,.0f}" for v in q_df["net_sales"]],
            textposition="outside",
            textfont=dict(size=10.5, color="#334155"),
            customdata=q_df["orders"],
            hovertemplate="<b>%{x}</b><br>Net Revenue: $%{y:,.2f}<br>Orders: %{customdata:,}<extra></extra>",
        )
    )
    if "gross_profit" in q_df.columns and q_df["gross_profit"].notna().any():
        fig.add_trace(
            go.Bar(
                x=q_df["quarter_label"],
                y=q_df["gross_profit"],
                name="Gross Profit",
                marker_color=SECONDARY,
                marker_cornerradius=5,
                hovertemplate="<b>%{x}</b><br>Gross Profit: $%{y:,.2f}<extra></extra>",
            )
        )

    max_y = float(q_df["net_sales"].max()) if not q_df.empty else 100
    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_layout(barmode="group", bargap=0.3)
    fig.update_yaxes(tickprefix="$", title_text="Amount (USD)", range=[0, max(max_y * 1.24, 1.0)])
    fig.update_xaxes(title_text="")
    return fig


# ============================================================================
# PROMOTION EFFECTIVENESS CHARTS
# ============================================================================

def chart_promo_vs_baseline(cmp_df: pd.DataFrame, height: int = 320) -> go.Figure:
    """Compare average per-order metrics for Promo vs. Ordinary Baseline."""
    fig = go.Figure()
    if cmp_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    categories = ["Avg Order Value (USD)", "Avg Discount / Order (USD)"]
    if "gross_profit" in cmp_df.columns:
        categories.append("Avg Profit / Order (USD)")

    color_map = {"Ordinary Baseline": SECONDARY}
    for _, row in cmp_df.iterrows():
        grp_name = str(row["promo_group"])
        orders = float(row["orders"]) if float(row["orders"]) > 0 else 1.0
        vals = [float(row["net_sales"]) / orders, float(row["discount_usd"]) / orders]
        if "gross_profit" in cmp_df.columns:
            vals.append(float(row["gross_profit"]) / orders)
        color = AMBER if grp_name.startswith("Promo:") else color_map.get(grp_name, PRIMARY)
        fig.add_trace(
            go.Bar(
                name=grp_name,
                x=categories,
                y=vals,
                marker_color=color,
                marker_cornerradius=6,
                text=[f"${v:,.2f}" for v in vals],
                textposition="outside",
                textfont=dict(size=10.5, color="#334155"),
                hovertemplate=f"<b>{grp_name}</b><br>%{{x}}: $%{{y:,.2f}}<extra></extra>",
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.14)
    fig.update_yaxes(tickprefix="$", title_text="Per-Order Average (USD)", rangemode="tozero")
    fig.update_xaxes(title_text="")
    return fig


def chart_discount_vs_revenue(promo_df: pd.DataFrame, height: int = 320) -> go.Figure:
    """Order-level scatter of Discount Amount vs. Net Revenue colored by promo status."""
    fig = go.Figure()
    if promo_df.empty or not {"order_id", "discount_usd", "net_sales", "promo_group"}.issubset(promo_df.columns):
        return _apply_base_layout(fig, height=height, show_legend=False)

    ord_df = promo_df.groupby(["order_id", "promo_group"], as_index=False).agg(
        discount_usd=("discount_usd", "sum"),
        net_sales=("net_sales", "sum"),
        gross_sales=("gross_sales", "sum"),
        units_sold=("quantity", "sum"),
    )
    ord_df["disc_pct"] = ord_df["discount_usd"] / ord_df["gross_sales"].replace(0, pd.NA) * 100.0

    for grp_name in sorted(ord_df["promo_group"].unique()):
        sub = ord_df[ord_df["promo_group"] == grp_name]
        color = AMBER if grp_name.startswith("Promo:") else PRIMARY
        fig.add_trace(
            go.Scatter(
                name=grp_name,
                x=sub["discount_usd"],
                y=sub["net_sales"],
                mode="markers",
                marker=dict(size=8, color=color, opacity=0.82, line=dict(width=1, color="#ffffff")),
                customdata=list(zip(sub["order_id"], sub["units_sold"], sub["disc_pct"].fillna(0))),
                hovertemplate=(
                    f"<b>{grp_name} · Order %{{customdata[0]}}</b><br>"
                    "Discount: $%{x:,.2f} (%{customdata[2]:.1f}%)<br>"
                    "Net Revenue: $%{y:,.2f}<br>"
                    "Units: %{customdata[1]:,}"
                    "<extra></extra>"
                ),
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_xaxes(tickprefix="$", title_text="Order Discount Amount (USD)", showgrid=True, gridcolor=GRID_COLOR)
    fig.update_yaxes(tickprefix="$", title_text="Order Net Revenue (USD)", rangemode="tozero")
    return fig


def chart_discount_distribution(promo_df: pd.DataFrame, height: int = 310) -> go.Figure:
    """Histogram/bar showing exact distribution of discount percentages across lines."""
    fig = go.Figure()
    if promo_df.empty or "discount_pct" not in promo_df.columns:
        return _apply_base_layout(fig, height=height, show_legend=False)

    disc_counts = (
        promo_df["discount_pct"].dropna().round(1).value_counts().sort_index().reset_index()
    )
    disc_counts.columns = ["discount_pct", "line_count"]
    if disc_counts.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    colors = [AMBER if float(p) >= 15 else PRIMARY for p in disc_counts["discount_pct"]]
    fig.add_trace(
        go.Bar(
            x=[f"{p:.1f}%" for p in disc_counts["discount_pct"]],
            y=disc_counts["line_count"],
            marker_color=colors,
            marker_cornerradius=6,
            text=disc_counts["line_count"],
            textposition="outside",
            textfont=dict(size=11, color="#334155"),
            hovertemplate="Discount Rate: %{x}<br>Line Items: %{y:,}<extra></extra>",
        )
    )
    max_y = float(disc_counts["line_count"].max())
    fig = _apply_base_layout(fig, height=height, show_legend=False)
    fig.update_xaxes(title_text="Applied Discount Rate (% of Gross Line Sales)")
    fig.update_yaxes(title_text="Line Items", range=[0, max(max_y * 1.24, 1.0)])
    return fig


def chart_promo_category_breakdown(promo_lines: pd.DataFrame, height: int = 310) -> go.Figure:
    """Grouped bar chart of promo-linked net revenue, discount, and gross profit by category."""
    fig = go.Figure()
    if promo_lines.empty or "category_label" not in promo_lines.columns:
        return _apply_base_layout(fig, height=height, show_legend=False)

    cat = promo_lines.groupby("category_label", as_index=False).agg(
        net_sales=("net_sales", "sum"),
        discount_usd=("discount_usd", "sum"),
        gross_profit=("gross_profit", "sum"),
        units_sold=("quantity", "sum"),
    ).sort_values("net_sales", ascending=False)

    fig.add_trace(
        go.Bar(
            name="Net Revenue",
            x=cat["category_label"],
            y=cat["net_sales"],
            marker_color=PRIMARY,
            marker_cornerradius=5,
            text=[f"${v:,.0f}" for v in cat["net_sales"]],
            textposition="outside",
            textfont=dict(size=10.5, color="#334155"),
            hovertemplate="<b>%{x}</b><br>Promo Net Revenue: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Gross Profit",
            x=cat["category_label"],
            y=cat["gross_profit"],
            marker_color=EMERALD,
            marker_cornerradius=5,
            text=[f"${v:,.0f}" for v in cat["gross_profit"]],
            textposition="outside",
            textfont=dict(size=10.5, color="#334155"),
            hovertemplate="<b>%{x}</b><br>Promo Gross Profit: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Discount Given",
            x=cat["category_label"],
            y=cat["discount_usd"],
            marker_color=AMBER,
            marker_cornerradius=5,
            text=[f"${v:,.0f}" for v in cat["discount_usd"]],
            textposition="outside",
            textfont=dict(size=10.5, color="#334155"),
            hovertemplate="<b>%{x}</b><br>Discount Amount: $%{y:,.2f}<extra></extra>",
        )
    )
    max_y = float(cat["net_sales"].max()) if not cat.empty else 100
    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.1)
    fig.update_yaxes(tickprefix="$", title_text="Amount (USD)", range=[0, max(max_y * 1.25, 1.0)])
    fig.update_xaxes(title_text="")
    return fig


def chart_promo_waterfall(
    gross_sales: float,
    discounts: float,
    refunds: float,
    cogs: float,
    height: int = 320,
) -> go.Figure:
    """Waterfall chart decomposing promotional Gross Sales to Gross Profit."""
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=["absolute", "relative", "relative", "total", "relative", "total"],
            x=["Gross Sales", "Discounts", "Refunds", "Net Revenue", "Net COGS", "Gross Profit"],
            y=[gross_sales, -discounts, -refunds, 0, -cogs, 0],
            text=[
                f"${gross_sales:,.2f}",
                f"-${discounts:,.2f}",
                f"-${refunds:,.2f}",
                f"${gross_sales - discounts - refunds:,.2f}",
                f"-${cogs:,.2f}",
                f"${gross_sales - discounts - refunds - cogs:,.2f}",
            ],
            textposition="outside",
            textfont=dict(size=10.5, color="#334155", family=FONT_FAMILY),
            connector=dict(line=dict(color="#cbd5e1", width=1.2)),
            increasing=dict(marker=dict(color=PRIMARY)),
            decreasing=dict(marker=dict(color=ROSE)),
            totals=dict(marker=dict(color=EMERALD)),
            hovertemplate="<b>%{x}</b><br>Amount: $%{y:,.2f}<extra></extra>",
        )
    )
    fig = _apply_base_layout(fig, height=height, show_legend=False, margin=dict(l=14, r=14, t=22, b=24))
    fig.update_yaxes(tickprefix="$", title_text="Amount (USD)", range=[0, max(gross_sales * 1.22, 1.0)])
    fig.update_xaxes(title_text="")
    return fig
