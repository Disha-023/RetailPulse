"""Validation helpers for RetailPulse CSV datasets."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import pandas as pd


@dataclass
class ValidationResult:
    """Structured result from validating a loaded dataset."""

    dataset_name: str
    exists: bool = True
    row_count: int = 0
    duplicate_rows: int = 0
    missing_columns: list[str] = field(default_factory=list)
    null_warnings: dict[str, int] = field(default_factory=dict)
    type_warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    is_valid: bool = True

    def summary_status(self) -> str:
        if not self.exists:
            return "Missing"
        if not self.is_valid or self.errors:
            return "Error"
        if self.duplicate_rows > 0 or self.null_warnings or self.type_warnings:
            return "Warning"
        return "OK"


def validate_dataframe(
    df: pd.DataFrame | None,
    dataset_name: str,
    required_columns: Iterable[str] = (),
    numeric_columns: Iterable[str] = (),
    date_columns: Iterable[str] = (),
    allow_null_columns: Iterable[str] = (),
    exists: bool = True,
    file_error: str | None = None,
) -> tuple[pd.DataFrame, ValidationResult]:
    """Validate schema, emptiness, duplicates, numeric types, and dates.

    Returns a safely coerced copy of the DataFrame (empty if invalid/missing)
    and a ValidationResult describing every check.
    """
    result = ValidationResult(dataset_name=dataset_name, exists=exists)

    if not exists or file_error:
        result.exists = exists
        result.is_valid = False
        if file_error:
            result.errors.append(file_error)
        return pd.DataFrame(), result

    if df is None:
        result.is_valid = False
        result.errors.append("Dataset failed to load.")
        return pd.DataFrame(), result

    clean_df = df.copy()
    clean_df.columns = [str(c).strip() for c in clean_df.columns]
    result.row_count = len(clean_df)

    if clean_df.empty:
        result.is_valid = False
        result.errors.append("Dataset is empty (0 rows).")
        return clean_df, result

    missing = [col for col in required_columns if col not in clean_df.columns]
    if missing:
        result.missing_columns = missing
        result.is_valid = False
        result.errors.append(f"Missing required columns: {', '.join(missing)}")

    # Duplicate row check
    result.duplicate_rows = int(clean_df.duplicated().sum())

    # Coerce and check numeric columns without fabricating missing financial values
    for col in numeric_columns:
        if col in clean_df.columns:
            before_nulls = int(clean_df[col].isna().sum())
            clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce")
            after_nulls = int(clean_df[col].isna().sum())
            coerced_bad = after_nulls - before_nulls
            if coerced_bad > 0:
                result.type_warnings.append(
                    f"Column '{col}' had {coerced_bad} non-numeric value(s) coerced to NaN."
                )

    # Coerce and check date columns
    for col in date_columns:
        if col in clean_df.columns:
            before_nulls = int(clean_df[col].isna().sum())
            clean_df[col] = pd.to_datetime(clean_df[col], errors="coerce")
            after_nulls = int(clean_df[col].isna().sum())
            coerced_bad = after_nulls - before_nulls
            if coerced_bad > 0:
                result.type_warnings.append(
                    f"Column '{col}' had {coerced_bad} invalid date value(s) coerced to NaT."
                )

    # Null check (excluding columns where nulls are semantically expected, e.g., promo_id)
    allowed_nulls = set(allow_null_columns)
    for col in clean_df.columns:
        null_count = int(clean_df[col].isna().sum())
        if null_count > 0 and col not in allowed_nulls:
            result.null_warnings[col] = null_count

    return clean_df, result
