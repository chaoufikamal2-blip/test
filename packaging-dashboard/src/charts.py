"""Plotly chart builders for the Streamlit dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px

TEMPLATE = "plotly_white"
COLOR = "#1f4e79"


def daily_duration_trend(df: pd.DataFrame):
    if "Date" not in df.columns or "Duration Min" not in df.columns:
        return px.line(title="Daily intervention duration trend")
    daily = df.groupby(df["Date"].dt.date, dropna=True)["Duration Min"].sum().reset_index(name="Duration Min")
    return px.line(daily, x="Date", y="Duration Min", markers=True, title="Daily intervention duration trend", template=TEMPLATE)


def duration_by_machine(df: pd.DataFrame):
    return _bar_sum(df, "Machine / Zone", "Duration Min", "Duration by machine / zone")


def records_by_intervention_type(df: pd.DataFrame):
    return _bar_count(df, "Type Intervention", "Records by intervention type")


def records_by_status(df: pd.DataFrame):
    return _bar_count(df, "Status", "Records by status")


def duration_by_shift(df: pd.DataFrame):
    return _bar_sum(df, "Shift", "Duration Min", "Duration by shift")


def top_causes(df: pd.DataFrame, n: int = 10):
    if "Cause / Problem" not in df.columns:
        return px.bar(title="Top 10 causes/problems")
    data = df["Cause / Problem"].fillna("Unspecified").value_counts().head(n).reset_index()
    data.columns = ["Cause / Problem", "Records"]
    return px.bar(data, x="Records", y="Cause / Problem", orientation="h", title="Top 10 causes/problems", template=TEMPLATE, color_discrete_sequence=[COLOR])


def repeat_issue_pareto(df: pd.DataFrame):
    if "Repeat Issue" not in df.columns or "Cause / Problem" not in df.columns:
        return px.bar(title="Repeat issue Pareto")
    repeat = df[df["Repeat Issue"].astype("string").str.strip().str.lower().isin({"yes", "oui", "y", "true", "1"})]
    data = repeat["Cause / Problem"].fillna("Unspecified").value_counts().head(10).reset_index()
    data.columns = ["Cause / Problem", "Repeat Records"]
    return px.bar(data, x="Repeat Records", y="Cause / Problem", orientation="h", title="Repeat issue Pareto", template=TEMPLATE, color_discrete_sequence=["#c0504d"])


def _bar_sum(df: pd.DataFrame, group_col: str, value_col: str, title: str):
    if group_col not in df.columns or value_col not in df.columns:
        return px.bar(title=title)
    data = df.groupby(group_col, dropna=False)[value_col].sum().sort_values(ascending=False).reset_index()
    return px.bar(data, x=group_col, y=value_col, title=title, template=TEMPLATE, color_discrete_sequence=[COLOR])


def _bar_count(df: pd.DataFrame, group_col: str, title: str):
    if group_col not in df.columns:
        return px.bar(title=title)
    data = df[group_col].fillna("Unspecified").value_counts().reset_index()
    data.columns = [group_col, "Records"]
    return px.bar(data, x=group_col, y="Records", title=title, template=TEMPLATE, color_discrete_sequence=[COLOR])
