"""Rounded enterprise KPI card components with crisp inline SVG icons."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st


_ICON_STYLES: dict[str, tuple[str, str, str]] = {
    "revenue": (
        "#eef2ff",
        "#4f46e5",
        '<path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ),
    "profit": (
        "#ecfdf5",
        "#059669",
        '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/><polyline points="17 6 23 6 23 12" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ),
    "orders": (
        "#eff6ff",
        "#2563eb",
        '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/><path d="M3 6h18M16 10a4 4 0 0 1-8 0" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ),
    "units": (
        "#f0f9ff",
        "#0284c7",
        '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/><polyline points="3.27 6.96 12 12.01 20.73 6.96" stroke="{c}" stroke-width="2" fill="none"/><line x1="12" y1="22.08" x2="12" y2="12" stroke="{c}" stroke-width="2"/>',
    ),
    "aov": (
        "#f5f3ff",
        "#7c3aed",
        '<rect x="2" y="5" width="20" height="14" rx="2" stroke="{c}" stroke-width="2" fill="none"/><line x1="2" y1="10" x2="22" y2="10" stroke="{c}" stroke-width="2"/>',
    ),
    "margin": (
        "#fffbeb",
        "#d97706",
        '<line x1="19" y1="5" x2="5" y2="19" stroke="{c}" stroke-width="2" stroke-linecap="round"/><circle cx="6.5" cy="6.5" r="2.5" stroke="{c}" stroke-width="2" fill="none"/><circle cx="17.5" cy="17.5" r="2.5" stroke="{c}" stroke-width="2" fill="none"/>',
    ),
    "category": (
        "#eef2ff",
        "#4f46e5",
        '<rect x="3" y="3" width="7" height="7" rx="1.5" stroke="{c}" stroke-width="2" fill="none"/><rect x="14" y="3" width="7" height="7" rx="1.5" stroke="{c}" stroke-width="2" fill="none"/><rect x="3" y="14" width="7" height="7" rx="1.5" stroke="{c}" stroke-width="2" fill="none"/><rect x="14" y="14" width="7" height="7" rx="1.5" stroke="{c}" stroke-width="2" fill="none"/>',
    ),
    "award": (
        "#ecfdf5",
        "#059669",
        '<circle cx="12" cy="8" r="5" stroke="{c}" stroke-width="2" fill="none"/><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ),
    "sku": (
        "#f0f9ff",
        "#0284c7",
        '<path d="M20.59 13.41 13.42 20.58a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82Z" stroke="{c}" stroke-width="2" stroke-linejoin="round" fill="none"/><circle cx="7" cy="7" r="1.5" fill="{c}"/>',
    ),
    "basket": (
        "#eef2ff",
        "#4f46e5",
        '<path d="M5 11l4-7M19 11l-4-7M2 11h20M3.5 11l1.6 7.4a2 2 0 0 0 2 1.6h9.8a2 2 0 0 0 2-1.6l1.7-7.4" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ),
    "link": (
        "#f0f9ff",
        "#0284c7",
        '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" stroke="{c}" stroke-width="2" stroke-linecap="round" fill="none"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" stroke="{c}" stroke-width="2" stroke-linecap="round" fill="none"/>',
    ),
    "calendar": (
        "#eff6ff",
        "#2563eb",
        '<rect x="3" y="4" width="18" height="18" rx="2" stroke="{c}" stroke-width="2" fill="none"/><line x1="16" y1="2" x2="16" y2="6" stroke="{c}" stroke-width="2" stroke-linecap="round"/><line x1="8" y1="2" x2="8" y2="6" stroke="{c}" stroke-width="2" stroke-linecap="round"/><line x1="3" y1="10" x2="21" y2="10" stroke="{c}" stroke-width="2"/>',
    ),
    "promo": (
        "#fffbeb",
        "#d97706",
        '<path d="M12 2 2 7l10 5 10-5-10-5ZM2 17l10 5 10-5M2 12l10 5 10-5" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"/>',
    ),
}


def render_kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    icon: str = "revenue",
    delta_text: str | None = None,
    delta_tone: str = "neutral",
) -> None:
    """Render a single styled KPI card."""
    bg, fg, path_tpl = _ICON_STYLES.get(icon, _ICON_STYLES["revenue"])
    svg_inner = path_tpl.format(c=fg)
    icon_html = (
        f'<div class="rp-kpi-icon" style="background:{bg};">'
        f'<svg width="16" height="16" viewBox="0 0 24 24">{svg_inner}</svg>'
        f'</div>'
    )

    delta_html = ""
    if delta_text:
        cls = "rp-delta-pos" if delta_tone == "positive" else (
            "rp-delta-neg" if delta_tone == "negative" else "rp-delta-neutral"
        )
        delta_html = f'<span class="{cls}">{html.escape(delta_text)}</span>'

    sub_html = f'<span class="rp-kpi-sub">{html.escape(subtitle)}</span>' if subtitle else ""
    footer_html = f'<div class="rp-kpi-footer">{sub_html}{delta_html}</div>' if (sub_html or delta_html) else ""

    st.markdown(
        f"""
        <div class="rp-kpi-card">
            <div>
                <div class="rp-kpi-top">
                    <div class="rp-kpi-label">{html.escape(label)}</div>
                    {icon_html}
                </div>
                <div class="rp-kpi-value">{html.escape(value)}</div>
            </div>
            {footer_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(items: list[dict[str, Any]], columns_per_row: int | None = None) -> None:
    """Render a responsive row (or grid) of KPI cards."""
    if not items:
        return
    cols_count = columns_per_row or len(items)
    for start in range(0, len(items), cols_count):
        chunk = items[start : start + cols_count]
        cols = st.columns(cols_count, gap="small")
        for col, item in zip(cols, chunk):
            with col:
                render_kpi_card(
                    label=str(item.get("label", "")),
                    value=str(item.get("value", "N/A")),
                    subtitle=str(item.get("subtitle", "")),
                    icon=str(item.get("icon", "revenue")),
                    delta_text=item.get("delta_text"),
                    delta_tone=str(item.get("delta_tone", "neutral")),
                )
