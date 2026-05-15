"""Excel export helpers for management reports."""

from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd

from kpi_engine import kpi_summary_frame


def dataframe_to_excel_bytes(sheet_name: str, df: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
        _format_workbook(writer, sheet_name[:31], df)
    return output.getvalue()


def executive_report_bytes(
    cleaned_data: pd.DataFrame,
    kpis: dict[str, Any],
    rca: pd.DataFrame,
    action_plan: pd.DataFrame,
    validation: pd.DataFrame,
) -> bytes:
    """Build a multi-sheet executive Excel report in memory."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        sheets = {
            "Executive Summary": kpi_summary_frame(kpis),
            "KPI Summary": kpi_summary_frame(kpis),
            "Machine Analysis": _series_to_frame(kpis.get("duration_by_machine_zone"), "Machine / Zone", "Duration Min"),
            "Repeat Issues": cleaned_data[cleaned_data.get("Repeat Issue", pd.Series(dtype="string")).astype("string").str.lower().isin({"yes", "oui", "y", "true", "1"})]
            if "Repeat Issue" in cleaned_data.columns
            else pd.DataFrame(),
            "RCA Recommendations": rca,
            "Action Plan": action_plan,
            "Data Quality Checks": validation,
            "Cleaned Data": cleaned_data,
        }
        for sheet, df in sheets.items():
            safe_df = df if isinstance(df, pd.DataFrame) else pd.DataFrame()
            safe_df.to_excel(writer, sheet_name=sheet[:31], index=False)
            _format_workbook(writer, sheet[:31], safe_df)
    return output.getvalue()


def _series_to_frame(value: object, index_name: str, value_name: str) -> pd.DataFrame:
    if isinstance(value, pd.Series):
        return value.rename(value_name).reset_index().rename(columns={"index": index_name})
    return pd.DataFrame(columns=[index_name, value_name])


def _format_workbook(writer: pd.ExcelWriter, sheet_name: str, df: pd.DataFrame) -> None:
    workbook = writer.book
    worksheet = writer.sheets[sheet_name]
    header = workbook.add_format({"bold": True, "bg_color": "#1F4E79", "font_color": "white", "border": 1})
    for col_num, value in enumerate(df.columns):
        worksheet.write(0, col_num, value, header)
        width = min(max(len(str(value)) + 2, 14), 45)
        worksheet.set_column(col_num, col_num, width)
