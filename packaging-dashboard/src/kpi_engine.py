"""KPI calculations for packaging performance."""

from __future__ import annotations

import pandas as pd


def _contains(series: pd.Series, text: str) -> pd.Series:
    return series.astype("string").str.contains(text, case=False, na=False)


def _yes(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.lower().isin({"yes", "oui", "y", "true", "1"})


def _top_label(series: pd.Series) -> str:
    clean = series.dropna()
    if clean.empty:
        return "N/A"
    return str(clean.idxmax())


def calculate_kpis(df: pd.DataFrame) -> dict[str, object]:
    """Calculate scalar KPIs and summary series from filtered packaging data."""
    total_records = int(len(df))
    duration = df.get("Duration Min", pd.Series(dtype="float64"))
    total_minutes = float(duration.sum(skipna=True)) if not duration.empty else 0.0
    total_hours = total_minutes / 60
    statuses = df.get("Status", pd.Series(index=df.index, dtype="string"))
    types = df.get("Type Intervention", pd.Series(index=df.index, dtype="string"))
    repeat = df.get("Repeat Issue", pd.Series(index=df.index, dtype="string"))

    closed_mask = _contains(statuses, "closed|done|fermé")
    open_mask = _contains(statuses, "open|follow|pending|progress|ouvert|suivi")
    repeat_mask = _yes(repeat)

    machine_duration = _group_sum(df, "Machine / Zone", "Duration Min")
    machine_records = _group_count(df, "Machine / Zone")
    problem_counts = _group_count(df, "Cause / Problem")

    return {
        "total_records": total_records,
        "total_duration_minutes": total_minutes,
        "total_duration_hours": total_hours,
        "average_duration_minutes": float(duration.mean(skipna=True)) if total_records and not duration.empty else 0.0,
        "unique_ot": int(df["N° OT"].nunique()) if "N° OT" in df.columns else 0,
        "corrective_records": int(_contains(types, "correct").sum()),
        "preventive_records": int(_contains(types, "prevent").sum()),
        "follow_up_records": int(_contains(statuses, "follow|suivi").sum()),
        "open_actions": int(open_mask.sum()),
        "closed_actions": int(closed_mask.sum()),
        "closure_rate": float(closed_mask.sum() / total_records) if total_records else 0.0,
        "repeat_issue_count": int(repeat_mask.sum()),
        "repeat_issue_percentage": float(repeat_mask.sum() / total_records) if total_records else 0.0,
        "top_machine_by_duration": _top_label(machine_duration),
        "top_machine_by_interventions": _top_label(machine_records),
        "top_recurring_problem": _top_label(problem_counts),
        "duration_by_shift": _group_sum(df, "Shift", "Duration Min"),
        "records_by_shift": _group_count(df, "Shift"),
        "duration_by_month": _group_sum(df, "Month", "Duration Min"),
        "records_by_month": _group_count(df, "Month"),
        "duration_by_machine_zone": machine_duration,
        "records_by_intervention_type": _group_count(df, "Type Intervention"),
        "status_distribution": _group_count(df, "Status"),
    }


def _group_sum(df: pd.DataFrame, group_col: str, value_col: str) -> pd.Series:
    if group_col not in df.columns or value_col not in df.columns:
        return pd.Series(dtype="float64")
    return df.groupby(group_col, dropna=False)[value_col].sum().sort_values(ascending=False)


def _group_count(df: pd.DataFrame, group_col: str) -> pd.Series:
    if group_col not in df.columns:
        return pd.Series(dtype="int64")
    return df.groupby(group_col, dropna=False).size().sort_values(ascending=False)


def kpi_summary_frame(kpis: dict[str, object]) -> pd.DataFrame:
    """Convert scalar KPI values into an Excel-friendly table."""
    rows = []
    for key, value in kpis.items():
        if not isinstance(value, pd.Series):
            rows.append({"KPI": key.replace("_", " ").title(), "Value": value})
    return pd.DataFrame(rows)
