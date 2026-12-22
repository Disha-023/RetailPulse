"""Plotly chart builders styled for RetailPulse enterprise aesthetics."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


# Cohesive, colorblind-friendly enterprise palette
PRIMARY = "#4f46e5"      # Indigo
PRIMARY_SOFT = "#818cf8"
SECONDARY = "#0ea5e9"    # Sky blue
EMERALD = "#059669"      # Positive
ROSE = "#dc2626"         # Negative / Bottom performers
AMBER = "#d97706"
SLATE = "#64748b"
GRID_COLOR = "#eef2f7"
AXIS_COLOR = "#cbd5e1"
TEXT_COLOR = "#0f172a"
FONT_FAMILY = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"

CATEGORY_COLORS = {
    "Office": "#4f46e5",
    "Home": "#0ea5e9",
    "Grocery": "#10b981",
}

CHANNEL_COLORS = {
    "Online": "#4f46e5",
    "In-Store": "#0ea5e9",
}


def _apply_base_layout(
    fig: go.Figure,
    height: int = 340,
    show_legend: bool = True,
    margin: dict[str, int] | None = None,
) -> go.Figure:
    fig.update_layout(
        height=height,
        font=dict(family=FONT_FAMILY, color=TEXT_COLOR, size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=margin or dict(l=12, r=18, t=22, b=16),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color="#475569"),
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(
            bgcolor="#0f172a",
            bordercolor="#0f172a",
            font=dict(color="#f8fafc", family=FONT_FAMILY, size=12),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=AXIS_COLOR,
        tickfont=dict(color="#475569", size=11),
        title_font=dict(color="#475569", size=11),
    )
    fig.update_yaxes(
        gridcolor=GRID_COLOR,
        zerolinecolor=AXIS_COLOR,
        linecolor="rgba(0,0,0,0)",
        tickfont=dict(color="#475569", size=11),
        title_font=dict(color="#475569", size=11),
    )
    return fig


def chart_sales_trend(monthly_df: pd.DataFrame, height: int = 340) -> go.Figure:
    """Line/area time-series chart of monthly revenue and gross profit."""
    fig = go.Figure()
    if monthly_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    has_profit = "gross_profit" in monthly_df.columns and monthly_df["gross_profit"].notna().any()

    fig.add_trace(
        go.Scatter(
            x=monthly_df["year_month"],
            y=monthly_df["net_sales"],
            name="Net Revenue",
            mode="lines+markers",
            line=dict(color=PRIMARY, width=2.6),
            marker=dict(size=6, color=PRIMARY, line=dict(width=1.5, color="#ffffff")),
            fill="tozeroy",
            fillcolor="rgba(79, 70, 229, 0.08)",
            customdata=monthly_df[["orders", "units_sold"]],
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Net Revenue: $%{y:,.2f}<br>"
                "Orders: %{customdata[0]:,}<br>"
                "Units Sold: %{customdata[1]:,}"
                "<extra></extra>"
            ),
        )
    )

    if has_profit:
        margin_vals = monthly_df["gross_margin_pct"].fillna(0) if "gross_margin_pct" in monthly_df.columns else [0] * len(monthly_df)
        fig.add_trace(
            go.Scatter(
                x=monthly_df["year_month"],
                y=monthly_df["gross_profit"],
                name="Gross Profit",
                mode="lines+markers",
                line=dict(color=SECONDARY, width=2.2),
                marker=dict(size=5.5, color=SECONDARY, line=dict(width=1.2, color="#ffffff")),
                customdata=margin_vals,
                hovertemplate=(
                    "<b>%{x|%b %Y}</b><br>"
                    "Gross Profit: $%{y:,.2f}<br>"
                    "Gross Margin: %{customdata:.1f}%"
                    "<extra></extra>"
                ),
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True)
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(dtick="M2", tickformat="%b '%y", title_text="")
    fig.update_yaxes(tickprefix="$", title_text="Amount (USD)", rangemode="tozero")
    return fig


def chart_category_donut(cat_df: pd.DataFrame, height: int = 340) -> go.Figure:
    """Donut chart showing revenue contribution share by category."""
    fig = go.Figure()
    if cat_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    colors = [CATEGORY_COLORS.get(str(c), PRIMARY) for c in cat_df["category_label"]]
    total_rev = float(cat_df["net_sales"].sum())

    fig.add_trace(
        go.Pie(
            labels=cat_df["category_label"],
            values=cat_df["net_sales"],
            hole=0.62,
            marker=dict(colors=colors, line=dict(color="#ffffff", width=2)),
            sort=False,
            textinfo="label+percent",
            textposition="outside",
            textfont=dict(size=11.5, color="#334155"),
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Net Revenue: $%{value:,.2f}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            ),
        )
    )

    fig = _apply_base_layout(fig, height=height, show_legend=False, margin=dict(l=20, r=20, t=24, b=24))
    fig.add_annotation(
        text=f"<span style='font-size:11px;color:#64748b;'>Total Revenue</span><br>"
             f"<b style='font-size:17px;color:#0f172a;'>${total_rev:,.0f}</b>",
        x=0.5,
        y=0.5,
        showarrow=False,
        align="center",
    )
    return fig


def chart_store_comparison(store_df: pd.DataFrame, height: int = 300) -> go.Figure:
    """Grouped bar chart comparing store revenue and gross profit (with order hover)."""
    fig = go.Figure()
    if store_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    has_profit = "gross_profit" in store_df.columns and store_df["gross_profit"].notna().any()

    fig.add_trace(
        go.Bar(
            x=store_df["store"],
            y=store_df["net_sales"],
            name="Net Revenue",
            marker_color=PRIMARY,
            marker_cornerradius=6,
            text=[f"${v:,.0f}" for v in store_df["net_sales"]],
            textposition="outside",
            textfont=dict(size=11, color="#334155"),
            customdata=store_df[["orders", "units_sold", "revenue_share_pct"]],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Net Revenue: $%{y:,.2f} (%{customdata[2]:.1f}%)<br>"
                "Orders: %{customdata[0]:,}<br>"
                "Units Sold: %{customdata[1]:,}"
                "<extra></extra>"
            ),
        )
    )

    if has_profit:
        fig.add_trace(
            go.Bar(
                x=store_df["store"],
                y=store_df["gross_profit"],
                name="Gross Profit",
                marker_color=SECONDARY,
                marker_cornerradius=6,
                text=[f"${v:,.0f}" for v in store_df["gross_profit"]],
                textposition="outside",
                textfont=dict(size=11, color="#334155"),
                customdata=store_df["gross_margin_pct"],
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Gross Profit: $%{y:,.2f}<br>"
                    "Gross Margin: %{customdata:.1f}%"
                    "<extra></extra>"
                ),
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True)
    max_val = float(store_df["net_sales"].max()) if not store_df.empty else 0.0
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.12)
    fig.update_yaxes(tickprefix="$", title_text="Amount (USD)", range=[0, max(max_val * 1.24, 1.0)])
    fig.update_xaxes(title_text="")
    return fig


def chart_channel_performance(chan_df: pd.DataFrame, height: int = 300) -> go.Figure:
    """Horizontal stacked comparison of revenue share vs order share by channel."""
    fig = go.Figure()
    if chan_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    metrics = ["Revenue Share (%)", "Order Share (%)"]
    for _, row in chan_df.iterrows():
        ch = str(row["channel"])
        color = CHANNEL_COLORS.get(ch, SLATE)
        vals = [float(row["revenue_share_pct"]), float(row["order_share_pct"])]
        aov_text = "N/A" if pd.isna(row["aov"]) else f"${float(row['aov']):,.2f}"
        fig.add_trace(
            go.Bar(
                name=ch,
                y=metrics,
                x=vals,
                orientation="h",
                marker_color=color,
                marker_line=dict(color="#ffffff", width=1.5),
                text=[f"{v:.1f}%" for v in vals],
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(color="#ffffff", size=12, family=FONT_FAMILY),
                hovertemplate=(
                    f"<b>{ch}</b><br>"
                    "%{y}: %{x:.1f}%<br>"
                    f"Net Revenue: ${float(row['net_sales']):,.2f}<br>"
                    f"Orders: {int(row['orders']):,}<br>"
                    f"AOV: {aov_text}"
                    "<extra></extra>"
                ),
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True, margin=dict(l=12, r=16, t=28, b=24))
    fig.update_layout(barmode="stack", bargap=0.4)
    fig.update_xaxes(range=[0, 100], ticksuffix="%", title_text="Share of Total (%)", showgrid=True, gridcolor=GRID_COLOR)
    fig.update_yaxes(showgrid=False, title_text="")
    return fig


def chart_horizontal_sku_bar(
    prod_df: pd.DataFrame,
    metric_col: str,
    metric_label: str,
    is_currency: bool = True,
    bar_color: str = PRIMARY,
    height: int = 340,
    top_n: int = 10,
    ascending: bool = False,
) -> go.Figure:
    """Reusable horizontal bar chart for top/bottom SKUs."""
    fig = go.Figure()
    if prod_df.empty or metric_col not in prod_df.columns:
        return _apply_base_layout(fig, height=height, show_legend=False)

    subset = prod_df.sort_values(metric_col, ascending=ascending).head(top_n).copy()
    # Reverse for top-down display in Plotly horizontal bar
    subset = subset.iloc[::-1]

    cat_series = subset["category_label"] if "category_label" in subset.columns else ["N/A"] * len(subset)
    text_vals = [
        f"${v:,.0f}" if is_currency else f"{int(round(v)):,}"
        for v in subset[metric_col]
    ]
    fmt_val = "$%{x:,.2f}" if is_currency else "%{x:,.0f}"

    fig.add_trace(
        go.Bar(
            x=subset[metric_col],
            y=subset["product_id"],
            orientation="h",
            marker_color=bar_color,
            marker_cornerradius=5,
            text=text_vals,
            textposition="outside",
            textfont=dict(size=11, color="#334155"),
            customdata=list(zip(cat_series, subset["revenue_share_pct"] if "revenue_share_pct" in subset.columns else [0]*len(subset))),
            hovertemplate=(
                "<b>%{y}</b> (%{customdata[0]})<br>"
                f"{metric_label}: {fmt_val}<br>"
                "Revenue Share: %{customdata[1]:.1f}%"
                "<extra></extra>"
            ),
        )
    )

    max_x = float(subset[metric_col].max()) if not subset.empty else 100
    fig = _apply_base_layout(fig, height=height, show_legend=False, margin=dict(l=12, r=42, t=12, b=28))
    fig.update_xaxes(
        tickprefix="$" if is_currency else "",
        title_text=metric_label,
        range=[0, max_x * 1.24 if max_x > 0 else 10],
        showgrid=True,
        gridcolor=GRID_COLOR,
    )
    fig.update_yaxes(showgrid=False, title_text="")
    return fig


def chart_product_pareto(prod_df: pd.DataFrame, height: int = 360) -> go.Figure:
    """Bar + cumulative percentage line chart showing SKU revenue contribution."""
    fig = go.Figure()
    if prod_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    ordered = prod_df.sort_values("net_sales", ascending=False).copy()
    ordered["cum_pct"] = ordered["revenue_share_pct"].cumsum()
    if "category_label" in ordered.columns:
        bar_colors = [CATEGORY_COLORS.get(str(c), PRIMARY) for c in ordered["category_label"]]
    else:
        bar_colors = [PRIMARY] * len(ordered)

    fig.add_trace(
        go.Bar(
            x=ordered["product_id"],
            y=ordered["revenue_share_pct"],
            name="SKU Revenue Share (%)",
            marker_color=bar_colors,
            marker_cornerradius=5,
            text=[f"{v:.1f}%" for v in ordered["revenue_share_pct"]],
            textposition="outside",
            textfont=dict(size=10, color="#334155"),
            customdata=ordered["net_sales"],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Share of Revenue: %{y:.1f}%<br>"
                "Net Revenue: $%{customdata:,.2f}"
                "<extra></extra>"
            ),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=ordered["product_id"],
            y=ordered["cum_pct"],
            name="Cumulative Share (%)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#0f172a", width=2),
            marker=dict(size=5.5, color="#0f172a"),
            hovertemplate="<b>%{x}</b><br>Cumulative Share: %{y:.1f}%<extra></extra>",
        )
    )

    fig = _apply_base_layout(fig, height=height, show_legend=True, margin=dict(l=12, r=18, t=24, b=24))
    max_share = float(ordered["revenue_share_pct"].max()) if not ordered.empty else 20
    fig.update_yaxes(
        ticksuffix="%",
        title_text="Individual Share (%)",
        range=[0, max_share * 1.32],
    )
    fig.update_layout(
        yaxis2=dict(
            title=dict(text="Cumulative Share (%)", font=dict(size=11, color="#475569")),
            overlaying="y",
            side="right",
            range=[0, 108],
            ticksuffix="%",
            showgrid=False,
            tickfont=dict(size=11, color="#475569"),
        ),
        hovermode="x unified",
    )
    fig.update_xaxes(title_text="Product SKU")
    return fig


def chart_category_rev_profit(cat_df: pd.DataFrame, height: int = 340) -> go.Figure:
    """Grouped bar chart comparing category net revenue vs gross profit."""
    fig = go.Figure()
    if cat_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    has_profit = "gross_profit" in cat_df.columns and cat_df["gross_profit"].notna().any()

    fig.add_trace(
        go.Bar(
            x=cat_df["category_label"],
            y=cat_df["net_sales"],
            name="Net Revenue",
            marker_color=PRIMARY,
            marker_cornerradius=6,
            text=[f"${v:,.0f}" for v in cat_df["net_sales"]],
            textposition="outside",
            textfont=dict(size=11, color="#334155"),
            customdata=cat_df[["units_sold", "revenue_share_pct"]],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Net Revenue: $%{y:,.2f} (%{customdata[1]:.1f}%)<br>"
                "Units Sold: %{customdata[0]:,}"
                "<extra></extra>"
            ),
        )
    )

    if has_profit:
        fig.add_trace(
            go.Bar(
                x=cat_df["category_label"],
                y=cat_df["gross_profit"],
                name="Gross Profit",
                marker_color=EMERALD,
                marker_cornerradius=6,
                text=[f"${v:,.0f}" for v in cat_df["gross_profit"]],
                textposition="outside",
                textfont=dict(size=11, color="#334155"),
                customdata=cat_df["gross_margin_pct"],
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Gross Profit: $%{y:,.2f}<br>"
                    "Gross Margin: %{customdata:.1f}%"
                    "<extra></extra>"
                ),
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True)
    max_y = float(cat_df["net_sales"].max()) if not cat_df.empty else 0.0
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.12)
    fig.update_yaxes(tickprefix="$", title_text="Amount (USD)", range=[0, max(max_y * 1.24, 1.0)])
    fig.update_xaxes(title_text="")
    return fig


def chart_category_margin(cat_df: pd.DataFrame, height: int = 320) -> go.Figure:
    """Horizontal bar chart comparing category gross margin percentages."""
    fig = go.Figure()
    if cat_df.empty or "gross_margin_pct" not in cat_df.columns:
        return _apply_base_layout(fig, height=height, show_legend=False)

    ordered = cat_df.sort_values("gross_margin_pct", ascending=True).copy()
    colors = [CATEGORY_COLORS.get(str(c), PRIMARY) for c in ordered["category_label"]]

    fig.add_trace(
        go.Bar(
            x=ordered["gross_margin_pct"],
            y=ordered["category_label"],
            orientation="h",
            marker_color=colors,
            marker_cornerradius=6,
            text=[f"{v:.2f}%" for v in ordered["gross_margin_pct"]],
            textposition="outside",
            textfont=dict(size=11.5, color="#334155"),
            customdata=ordered[["gross_profit", "net_sales"]],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Gross Margin: %{x:.2f}%<br>"
                "Gross Profit: $%{customdata[0]:,.2f}<br>"
                "Net Revenue: $%{customdata[1]:,.2f}"
                "<extra></extra>"
            ),
        )
    )

    max_m = float(ordered["gross_margin_pct"].max()) if not ordered.empty else 60
    min_m = float(ordered["gross_margin_pct"].min()) if not ordered.empty else 0
    low_bound = max(0.0, min_m - 6.0) if min_m > 10 else 0.0

    fig = _apply_base_layout(fig, height=height, show_legend=False, margin=dict(l=12, r=46, t=16, b=24))
    fig.update_xaxes(
        ticksuffix="%",
        title_text="Gross Margin (%)",
        range=[low_bound, max_m + 5.0],
        showgrid=True,
        gridcolor=GRID_COLOR,
    )
    fig.update_yaxes(showgrid=False, title_text="")
    return fig


def chart_category_product_mix(mix_df: pd.DataFrame, height: int = 360) -> go.Figure:
    """Treemap showing SKU revenue mix nested cleanly inside categories."""
    if mix_df.empty:
        return _apply_base_layout(go.Figure(), height=height, show_legend=False)

    fig = px.treemap(
        mix_df,
        path=["category_label", "product_id"],
        values="net_sales",
        color="category_label",
        color_discrete_map=CATEGORY_COLORS,
        custom_data=["units_sold", "share_within_category_pct"],
    )
    fig.update_traces(
        texttemplate="<b>%{label}</b><br>$%{value:,.0f}<br>%{percentParent:.1%} of cat.",
        textfont=dict(size=12, family=FONT_FAMILY, color="#ffffff"),
        marker=dict(line=dict(width=2, color="#ffffff")),
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Net Revenue: $%{value:,.2f}<br>"
            "Units Sold: %{customdata[0]:,}<br>"
            "Share Within Category: %{customdata[1]:.1f}%"
            "<extra></extra>"
        ),
    )
    fig.update_layout(
        height=height,
        margin=dict(l=4, r=4, t=8, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT_FAMILY),
        hoverlabel=dict(
            bgcolor="#0f172a",
            bordercolor="#0f172a",
            font=dict(color="#f8fafc", family=FONT_FAMILY, size=12),
        ),
    )
    return fig


def chart_category_stacked_mix(mix_df: pd.DataFrame, height: int = 360) -> go.Figure:
    """Stacked horizontal bar chart of top SKU contribution within each category."""
    fig = go.Figure()
    if mix_df.empty:
        return _apply_base_layout(fig, height=height, show_legend=False)

    # Color shades per rank within category (1st = darkest indigo, 4th = softest)
    rank_shades = ["#312e81", "#4f46e5", "#818cf8", "#c7d2fe", "#e0e7ff"]
    ranked = mix_df.sort_values(["category_label", "net_sales"], ascending=[True, False]).copy()
    ranked["rank_in_cat"] = ranked.groupby("category_label").cumcount()

    for r in sorted(ranked["rank_in_cat"].unique()):
        sub = ranked[ranked["rank_in_cat"] == r]
        color = rank_shades[min(int(r), len(rank_shades) - 1)]
        fig.add_trace(
            go.Bar(
                name=f"Rank #{r + 1} SKU",
                y=sub["category_label"],
                x=sub["share_within_category_pct"],
                orientation="h",
                marker_color=color,
                marker_line=dict(color="#ffffff", width=1.5),
                text=[f"{pid}<br>{pct:.1f}%" for pid, pct in zip(sub["product_id"], sub["share_within_category_pct"])],
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(color="#ffffff" if r <= 2 else "#1e293b", size=11, family=FONT_FAMILY),
                customdata=list(zip(sub["product_id"], sub["net_sales"], sub["units_sold"])),
                hovertemplate=(
                    "<b>%{y} · %{customdata[0]}</b><br>"
                    "Share of Category: %{x:.1f}%<br>"
                    "Net Revenue: $%{customdata[1]:,.2f}<br>"
                    "Units Sold: %{customdata[2]:,}"
                    "<extra></extra>"
                ),
            )
        )

    fig = _apply_base_layout(fig, height=height, show_legend=True, margin=dict(l=12, r=18, t=28, b=24))
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_xaxes(range=[0, 100], ticksuffix="%", title_text="Share of Category Revenue (%)", showgrid=True, gridcolor=GRID_COLOR)
    fig.update_yaxes(showgrid=False, title_text="")
    return fig
