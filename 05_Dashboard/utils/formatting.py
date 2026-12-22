"""Formatting helpers for currency, numbers, percentages, and labels.

Source datasets store all monetary values in USD (*_usd columns), so currency
is formatted in USD ($) rather than INR.
"""

from __future__ import annotations

import math
from typing import Any


CURRENCY_CODE = "USD"
CURRENCY_SYMBOL = "$"


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(math.isnan(float(value)))
    except (TypeError, ValueError):
        return False


def format_currency(value: Any, decimals: int = 2, compact: bool = False) -> str:
    """Format a numeric monetary value in USD."""
    if _is_missing(value):
        return "N/A"
    num = float(value)
    sign = "-" if num < 0 else ""
    abs_num = abs(num)

    if compact:
        if abs_num >= 1_000_000:
            return f"{sign}{CURRENCY_SYMBOL}{abs_num / 1_000_000:,.2f}M"
        if abs_num >= 10_000:
            return f"{sign}{CURRENCY_SYMBOL}{abs_num / 1_000:,.1f}K"

    return f"{sign}{CURRENCY_SYMBOL}{abs_num:,.{decimals}f}"


def format_number(value: Any, decimals: int = 0) -> str:
    """Format a numeric count or quantity."""
    if _is_missing(value):
        return "N/A"
    num = float(value)
    if decimals == 0:
        return f"{int(round(num)):,}"
    return f"{num:,.{decimals}f}"


def format_percent(value: Any, decimals: int = 1, signed: bool = False) -> str:
    """Format a percentage already expressed on a 0-100 scale."""
    if _is_missing(value):
        return "N/A"
    num = float(value)
    if signed:
        return f"{num:+,.{decimals}f}%"
    return f"{num:,.{decimals}f}%"


def format_channel_label(value: str) -> str:
    """Convert raw channel tokens like 'in_store' to 'In-Store'."""
    if not isinstance(value, str) or not value.strip():
        return "Unknown"
    mapping = {
        "in_store": "In-Store",
        "online": "Online",
    }
    key = value.strip().lower()
    return mapping.get(key, key.replace("_", " ").title())


def format_category_label(value: str) -> str:
    """Format category tokens using title case matching SQL INITCAP."""
    if not isinstance(value, str) or not value.strip():
        return "Unknown"
    return value.strip().title()


def format_region_label(value: str) -> str:
    """Format store region tokens using title case."""
    if not isinstance(value, str) or not value.strip():
        return "Unknown"
    return value.strip().title()


def format_store_label(store_id: str, region: str | None = None) -> str:
    """Format store label with region context when available."""
    sid = str(store_id).strip() if store_id is not None else "Unknown"
    if region and isinstance(region, str) and region.strip():
        return f"{sid} ({region.strip().title()})"
    return sid
