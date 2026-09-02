"""
cleaning_engine.py
Core automation logic for the Data Cleaning module.
Kept separate from the UI so it can be unit-tested or reused by
future automation modules (email, file, scheduled jobs, etc.)
"""

import pandas as pd
import io


def read_uploaded_file(uploaded_file):
    """
    Read an uploaded CSV or Excel file into a pandas DataFrame.
    Returns (dataframe, file_type)
    """
    filename = uploaded_file.name.lower()

    if filename.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
        file_type = "csv"
    elif filename.endswith((".xlsx", ".xls")):
        df = pd.read_excel(uploaded_file, engine="openpyxl")
        file_type = "excel"
    else:
        raise ValueError("Unsupported file type. Please upload a .csv or .xlsx file.")

    return df, file_type


def clean_dataframe(df, remove_duplicates=True, trim_spaces=True,
                     remove_empty_rows=True):
    """
    Apply the selected cleaning operations to a DataFrame.
    Returns (cleaned_df, summary_dict)
    """
    original_rows = len(df)
    cleaned = df.copy()
    summary = {
        "original_rows": original_rows,
        "duplicates_removed": 0,
        "empty_rows_removed": 0,
        "cells_trimmed": 0,
    }

    # 1. Trim leading/trailing whitespace on all text (object) columns
    if trim_spaces:
        text_cols = cleaned.select_dtypes(include="object").columns
        trimmed_count = 0
        for col in text_cols:
            before = cleaned[col].astype(str)
            after = before.str.strip()
            trimmed_count += (before != after).sum()
            cleaned[col] = after.where(cleaned[col].notna(), cleaned[col])
        summary["cells_trimmed"] = int(trimmed_count)

    # 2. Remove fully empty rows (every cell is NaN, or a blank/whitespace string)
    if remove_empty_rows:
        before_rows = len(cleaned)

        def _is_blank_cell(value):
            if pd.isna(value):
                return True
            return isinstance(value, str) and value.strip() == ""

        mask_all_empty = cleaned.apply(
            lambda row: all(_is_blank_cell(v) for v in row), axis=1
        )
        cleaned = cleaned[~mask_all_empty]
        summary["empty_rows_removed"] = int(before_rows - len(cleaned))

    # 3. Remove duplicate rows
    if remove_duplicates:
        before_rows = len(cleaned)
        cleaned = cleaned.drop_duplicates()
        summary["duplicates_removed"] = int(before_rows - len(cleaned))

    cleaned = cleaned.reset_index(drop=True)
    summary["final_rows"] = len(cleaned)

    return cleaned, summary


def dataframe_to_bytes(df, file_type):
    """
    Convert a cleaned DataFrame back into downloadable bytes,
    matching the original file type (csv or excel).
    """
    buffer = io.BytesIO()

    if file_type == "csv":
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        return csv_bytes, "text/csv", "cleaned_data.csv"
    else:
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Cleaned Data")
        return buffer.getvalue(), (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ), "cleaned_data.xlsx"
