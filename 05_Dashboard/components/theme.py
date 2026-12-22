"""Global theme injection and reusable layout primitives."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Iterable

import streamlit as st


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
CSS_PATH = ASSETS_DIR / "style.css"


def apply_global_theme() -> None:
    """Inject RetailPulse global CSS stylesheet."""
    if CSS_PATH.exists():
        css = CSS_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_page_header(
    title: str,
    subtitle: str,
    eyebrow: str = "RETAILPULSE ANALYTICS",
    pills: Iterable[tuple[str, str]] = (),
    show_live_dot: bool = False,
) -> None:
    """Render a consistent enterprise page header with optional metadata pills."""
    pill_html_parts: list[str] = []
    for idx, (label, value) in enumerate(pills):
        dot = '<span class="rp-pill-dot"></span>' if (show_live_dot and idx == 0) else ""
        pill_html_parts.append(
            f'<span class="rp-pill">{dot}{html.escape(label)}: <strong>{html.escape(value)}</strong></span>'
        )
    pills_block = f'<div class="rp-header-pills">{"".join(pill_html_parts)}</div>' if pill_html_parts else ""

    st.markdown(
        f"""
        <div class="rp-page-header">
            <div>
                <div class="rp-page-eyebrow">{html.escape(eyebrow)}</div>
                <h1 class="rp-page-title">{html.escape(title)}</h1>
                <div class="rp-page-subtitle">{html.escape(subtitle)}</div>
            </div>
            {pills_block}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str = "") -> None:
    """Render a clean section title and short descriptor."""
    sub_html = f'<div class="rp-section-subtitle">{html.escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="rp-section-title">{html.escape(title)}</div>{sub_html}',
        unsafe_allow_html=True,
    )


def render_card_header(title: str, description: str = "") -> None:
    """Render a compact chart/table card header inside a bordered container."""
    desc_html = f'<div class="rp-card-desc">{html.escape(description)}</div>' if description else ""
    st.markdown(
        f'<div class="rp-card-title">{html.escape(title)}</div>{desc_html}',
        unsafe_allow_html=True,
    )


def render_insight_card(tag: str, headline: str, body: str, tone: str = "default") -> None:
    """Render a data-driven insight card with semantic left border."""
    allowed_tones = {"default", "positive", "warning", "info", "negative"}
    cls_tone = tone if tone in allowed_tones else "default"
    st.markdown(
        f"""
        <div class="rp-insight-card {cls_tone}">
            <div class="rp-insight-tag">{html.escape(tag)}</div>
            <div class="rp-insight-headline">{html.escape(headline)}</div>
            <div class="rp-insight-body">{html.escape(body)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_note_banner(message: str) -> None:
    """Render a subtle informational banner."""
    st.markdown(
        f'<div class="rp-note-banner">{html.escape(message)}</div>',
        unsafe_allow_html=True,
    )
