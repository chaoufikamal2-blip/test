"""Excel loading and data-quality validation utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

PACKAGING_SHEET = "Packaging_Data"
ACTION_PLAN_SHEET = "Action_Plan"
EXPECTED_SHEETS = ["Dashboard", PACKAGING_SHEET, ACTION_PLAN_SHEET, "Calculations", "Lists"]
REQUIRED_PACKAGING_COLUMNS = [
    "Date",
    "N° OT",
    "Shift",
    "Machine / Zone",
    "Type Intervention",
    "Start Time",
    "End Time",
    "Duration Min",
    "Cause / Problem",
    "Status",
    "Repeat Issue",
]
VALID_STATUSES = {"Open", "Closed", "Follow-up", "In Progress", "Pending", "Done", "Ouvert", "Fermé", "Suivi"}
VALID_REPEAT_VALUES = {"Yes", "No", "Oui", "Non", "Y", "N", "True", "False", "1", "0"}


@dataclass(frozen=True)
class WorkbookStructure:
    """Workbook structure discovered during inspection."""

    sheets: list[str]
    packaging_columns: list[str]
    action_plan_columns: list[str]


def clean_column_name(column: object) -> str:
    """Normalize a workbook column label without changing business wording."""
    return " ".join(str(column).replace("\n", " ").split()).strip()


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of *df* with whitespace-normalized column names."""
    cleaned = df.copy()
    cleaned.columns = [clean_column_name(col) for col in cleaned.columns]
    return cleaned


def inspect_workbook(path: str | Path) -> WorkbookStructure:
    """Return sheet names and relevant column names for the workbook."""
    excel_path = Path(path)
    workbook = pd.ExcelFile(excel_path)
    packaging_columns: list[str] = []
    action_columns: list[str] = []
    if PACKAGING_SHEET in workbook.sheet_names:
        packaging_columns = list(clean_columns(pd.read_excel(excel_path, sheet_name=PACKAGING_SHEET, nrows=0)).columns)
    if ACTION_PLAN_SHEET in workbook.sheet_names:
        action_columns = list(clean_columns(pd.read_excel(excel_path, sheet_name=ACTION_PLAN_SHEET, nrows=0)).columns)
    return WorkbookStructure(workbook.sheet_names, packaging_columns, action_columns)


def _coerce_time(value: object) -> object:
    if pd.isna(value):
        return pd.NA
    if hasattr(value, "strftime"):
        try:
            return value.strftime("%H:%M")
        except ValueError:
            return value
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return value
    return parsed.strftime("%H:%M")


def load_packaging_data(path: str | Path, sheet_name: str = PACKAGING_SHEET) -> pd.DataFrame:
    """Load and clean Packaging_Data while preserving the source workbook on disk."""
    df = pd.read_excel(path, sheet_name=sheet_name)
    df = clean_columns(df).dropna(how="all").reset_index(drop=True)

    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    if "Duration Min" in df.columns:
        df["Duration Min"] = pd.to_numeric(df["Duration Min"], errors="coerce")
    for column in ("Start Time", "End Time"):
        if column in df.columns:
            df[column] = df[column].map(_coerce_time)
    if "Month" not in df.columns and "Date" in df.columns:
        df["Month"] = df["Date"].dt.to_period("M").astype("string")
    if "ISO Week" not in df.columns and "Date" in df.columns:
        df["ISO Week"] = df["Date"].dt.isocalendar().week.astype("Int64")
    return df


def load_action_plan(path: str | Path, sheet_name: str = ACTION_PLAN_SHEET) -> pd.DataFrame:
    """Load Action_Plan if present; return an empty table when absent."""
    workbook = pd.ExcelFile(path)
    if sheet_name not in workbook.sheet_names:
        return pd.DataFrame()
    df = clean_columns(pd.read_excel(path, sheet_name=sheet_name)).dropna(how="all").reset_index(drop=True)
    if "Deadline" in df.columns:
        df["Deadline"] = pd.to_datetime(df["Deadline"], errors="coerce")
    return df


def missing_required_columns(df: pd.DataFrame, required: Iterable[str] = REQUIRED_PACKAGING_COLUMNS) -> list[str]:
    """List required business columns not present in the cleaned dataframe."""
    return [column for column in required if column not in df.columns]


def _row_numbers(mask: pd.Series) -> list[int]:
    return [int(idx) + 2 for idx in mask[mask].index]


def _add_issue(issues: list[dict[str, object]], error_type: str, mask: pd.Series, severity: str) -> None:
    count = int(mask.sum())
    if count:
        issues.append(
            {
                "Error type": error_type,
                "Count": count,
                "Affected rows": ", ".join(map(str, _row_numbers(mask))),
                "Severity": severity,
            }
        )


def validate_packaging_data(df: pd.DataFrame) -> pd.DataFrame:
    """Create a management-friendly validation summary for Packaging_Data."""
    issues: list[dict[str, object]] = []
    index = df.index

    for column in missing_required_columns(df):
        issues.append({"Error type": f"Missing required column: {column}", "Count": 1, "Affected rows": "All", "Severity": "High"})

    if "Date" in df.columns:
        _add_issue(issues, "Missing Date", df["Date"].isna(), "High")
    if "Machine / Zone" in df.columns:
        _add_issue(issues, "Missing Machine / Zone", df["Machine / Zone"].isna() | df["Machine / Zone"].astype("string").str.strip().eq(""), "High")
    if "Type Intervention" in df.columns:
        _add_issue(issues, "Missing Type Intervention", df["Type Intervention"].isna() | df["Type Intervention"].astype("string").str.strip().eq(""), "Medium")
    if "Duration Min" in df.columns:
        _add_issue(issues, "Missing Duration Min", df["Duration Min"].isna(), "High")
        _add_issue(issues, "Duration Min <= 0", df["Duration Min"].fillna(1).le(0), "High")
    if "Status" in df.columns:
        status = df["Status"].astype("string").str.strip()
        _add_issue(issues, "Invalid Status", status.notna() & ~status.isin(VALID_STATUSES), "Medium")
    if "Repeat Issue" in df.columns:
        repeat = df["Repeat Issue"].astype("string").str.strip()
        _add_issue(issues, "Invalid Repeat Issue", repeat.notna() & ~repeat.isin(VALID_REPEAT_VALUES), "Medium")
    duplicate_cols = [col for col in ["N° OT", "Date", "Shift"] if col in df.columns]
    if len(duplicate_cols) == 3:
        _add_issue(issues, "Duplicate OT + Date + Shift", df.duplicated(subset=duplicate_cols, keep=False), "Medium")
    if {"Type Intervention", "Cause / Problem"}.issubset(df.columns):
        corrective = df["Type Intervention"].astype("string").str.contains("correct", case=False, na=False)
        missing_cause = df["Cause / Problem"].isna() | df["Cause / Problem"].astype("string").str.strip().eq("")
        _add_issue(issues, "Missing Cause / Problem for corrective interventions", corrective & missing_cause, "High")

    return pd.DataFrame(issues, columns=["Error type", "Count", "Affected rows", "Severity"])
