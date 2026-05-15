"""Streamlit application for Packaging Performance & RCA Dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

import charts
from data_loader import inspect_workbook, load_action_plan, load_packaging_data, validate_packaging_data
from export_report import dataframe_to_excel_bytes, executive_report_bytes
from kpi_engine import calculate_kpis, kpi_summary_frame
from rca_engine import build_rca_recommendations
from sample_data import demo_action_plan, demo_packaging_data

DEFAULT_WORKBOOK = Path(__file__).resolve().parents[1] / "data" / "Packaging_Performance_RCA_Dashboard_Kamal(1).xlsx"


st.set_page_config(page_title="Packaging Performance & RCA Dashboard", page_icon="📦", layout="wide")


@st.cache_data(show_spinner=False)
def _load(path: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    return load_packaging_data(path), load_action_plan(path)


def main() -> None:
    st.title("📦 Packaging Performance & RCA Dashboard")
    st.caption("Industrial maintenance performance, RCA focus, and action-oriented management reporting.")

    workbook_path = st.sidebar.text_input("Excel workbook path", value=str(DEFAULT_WORKBOOK))
    preview_mode = not Path(workbook_path).exists()
    if preview_mode:
        st.warning(
            "Preview mode: the source workbook was not found, so the dashboard is using built-in demo data. "
            "Place `Packaging_Performance_RCA_Dashboard_Kamal(1).xlsx` in `data/` for live analysis."
        )
        data, action_plan = demo_packaging_data(), demo_action_plan()
        with st.sidebar.expander("Workbook structure", expanded=False):
            st.write("Preview dataset", "Built-in demo records")
            st.write("Packaging_Data columns", list(data.columns))
    else:
        structure = inspect_workbook(workbook_path)
        with st.sidebar.expander("Workbook structure", expanded=False):
            st.write("Sheets", structure.sheets)
            st.write("Packaging_Data columns", structure.packaging_columns)
        data, action_plan = _load(workbook_path)
    filtered = _filters(data)
    kpis = calculate_kpis(filtered)
    validation = validate_packaging_data(data)
    rca = build_rca_recommendations(filtered)

    _executive_summary(kpis)
    _performance_analysis(filtered)
    _rca_focus(kpis, rca)
    _action_plan(action_plan, rca)
    _data_quality(validation, data)
    _exports(filtered, kpis, rca, action_plan, validation)


def _filters(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")
    filtered = df.copy()
    if "Date" in filtered.columns and filtered["Date"].notna().any():
        min_date = filtered["Date"].min().date()
        max_date = filtered["Date"].max().date()
        start, end = st.sidebar.date_input("Date filter", value=(min_date, max_date), min_value=min_date, max_value=max_date)
        filtered = filtered[(filtered["Date"].dt.date >= start) & (filtered["Date"].dt.date <= end)]
    for label, column in [
        ("Shift", "Shift"),
        ("Machine / Zone", "Machine / Zone"),
        ("Intervention Type", "Type Intervention"),
        ("Status", "Status"),
        ("Repeat Issue", "Repeat Issue"),
    ]:
        if column in filtered.columns:
            options = sorted([str(value) for value in filtered[column].dropna().unique()])
            selection = st.sidebar.multiselect(f"{label} filter", options=options)
            if selection:
                filtered = filtered[filtered[column].astype(str).isin(selection)]
    return filtered


def _executive_summary(kpis: dict[str, object]) -> None:
    st.header("A. Executive Summary")
    cols = st.columns(4)
    metrics = [
        ("Total Records", kpis["total_records"]),
        ("Total Hours", f"{kpis['total_duration_hours']:.1f}"),
        ("Corrective Records", kpis["corrective_records"]),
        ("Preventive Records", kpis["preventive_records"]),
        ("Follow-up/Open", kpis["open_actions"]),
        ("Repeat Issues", kpis["repeat_issue_count"]),
        ("Closure Rate", f"{kpis['closure_rate']:.0%}"),
        ("Average Duration", f"{kpis['average_duration_minutes']:.1f} min"),
    ]
    for idx, (label, value) in enumerate(metrics):
        cols[idx % 4].metric(label, value)


def _performance_analysis(df: pd.DataFrame) -> None:
    st.header("B. Performance Analysis")
    left, right = st.columns(2)
    left.plotly_chart(charts.daily_duration_trend(df), use_container_width=True)
    right.plotly_chart(charts.duration_by_machine(df), use_container_width=True)
    left.plotly_chart(charts.records_by_intervention_type(df), use_container_width=True)
    right.plotly_chart(charts.records_by_status(df), use_container_width=True)
    left.plotly_chart(charts.duration_by_shift(df), use_container_width=True)
    right.plotly_chart(charts.top_causes(df), use_container_width=True)
    st.plotly_chart(charts.repeat_issue_pareto(df), use_container_width=True)


def _rca_focus(kpis: dict[str, object], rca: pd.DataFrame) -> None:
    st.header("C. RCA Focus")
    c1, c2, c3 = st.columns(3)
    c1.info(f"Top duration loss area: **{kpis['top_machine_by_duration']}**")
    c2.info(f"Top intervention area: **{kpis['top_machine_by_interventions']}**")
    c3.info(f"Top recurring topic: **{kpis['top_recurring_problem']}**")
    if rca.empty:
        st.success("No RCA recommendation generated for the current filter selection.")
        return
    st.dataframe(rca.style.applymap(_priority_style, subset=["Priority"]), use_container_width=True)


def _priority_style(value: object) -> str:
    return {"High": "background-color: #f4cccc", "Medium": "background-color: #fce5cd", "Low": "background-color: #d9ead3"}.get(str(value), "")


def _action_plan(action_plan: pd.DataFrame, rca: pd.DataFrame) -> None:
    st.header("D. Action Plan")
    if action_plan.empty:
        st.warning("No Action_Plan sheet data available.")
    else:
        plan = action_plan.copy()
        if "Deadline" in plan.columns:
            plan["Overdue"] = plan["Deadline"].notna() & (plan["Deadline"] < pd.Timestamp.today().normalize())
        if "Status" in plan.columns:
            st.bar_chart(plan["Status"].fillna("Unspecified").value_counts())
        st.subheader("Open / follow-up actions")
        if "Status" in plan.columns:
            open_plan = plan[plan["Status"].astype("string").str.contains("open|follow|pending|progress|ouvert|suivi", case=False, na=False)]
        else:
            open_plan = plan
        st.dataframe(open_plan, use_container_width=True)
    st.subheader("Recommended next actions from RCA engine")
    st.dataframe(rca[["Problem", "Recommended corrective action", "Priority", "Owner suggestion", "Verification method"]] if not rca.empty else rca, use_container_width=True)


def _data_quality(validation: pd.DataFrame, data: pd.DataFrame) -> None:
    st.header("E. Data Quality")
    if validation.empty:
        st.success("No data-quality issues found by the configured validation checks.")
    else:
        st.dataframe(validation, use_container_width=True)
        with st.expander("Affected source rows"):
            st.dataframe(data, use_container_width=True)


def _exports(df: pd.DataFrame, kpis: dict[str, object], rca: pd.DataFrame, action_plan: pd.DataFrame, validation: pd.DataFrame) -> None:
    st.header("Export options")
    c1, c2, c3, c4 = st.columns(4)
    c1.download_button("Cleaned data Excel", dataframe_to_excel_bytes("Cleaned Data", df), "cleaned_packaging_data.xlsx")
    c2.download_button("KPI summary Excel", dataframe_to_excel_bytes("KPI Summary", kpi_summary_frame(kpis)), "kpi_summary.xlsx")
    c3.download_button("RCA action plan Excel", dataframe_to_excel_bytes("RCA Recommendations", rca), "rca_action_plan.xlsx")
    c4.download_button("Full executive report", executive_report_bytes(df, kpis, rca, action_plan, validation), "packaging_executive_report.xlsx")


if __name__ == "__main__":
    main()
