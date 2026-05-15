from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from kpi_engine import calculate_kpis
from rca_engine import build_rca_recommendations


def sample_data():
    return pd.DataFrame(
        {
            "Date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"]),
            "N° OT": ["OT1", "OT2", "OT3"],
            "Shift": ["A", "B", "A"],
            "Machine / Zone": ["Line 1", "Line 1", "Line 2"],
            "Type Intervention": ["Corrective", "Preventive", "Corrective"],
            "Duration Min": [60, 30, 90],
            "Cause / Problem": ["Sensor jam", "PM check", "Sensor jam"],
            "Status": ["Closed", "Open", "Follow-up"],
            "Repeat Issue": ["Yes", "No", "Yes"],
            "Month": ["2026-01", "2026-01", "2026-01"],
        }
    )


def test_kpi_totals_are_calculated_correctly():
    kpis = calculate_kpis(sample_data())

    assert kpis["total_records"] == 3
    assert kpis["total_duration_minutes"] == 180
    assert kpis["corrective_records"] == 2
    assert kpis["preventive_records"] == 1
    assert kpis["unique_ot"] == 3


def test_duration_hours_equals_total_minutes_divided_by_60():
    kpis = calculate_kpis(sample_data())

    assert kpis["total_duration_hours"] == kpis["total_duration_minutes"] / 60


def test_closure_rate_formula_works():
    kpis = calculate_kpis(sample_data())

    assert kpis["closure_rate"] == 1 / 3


def test_repeat_issue_count_works():
    kpis = calculate_kpis(sample_data())

    assert kpis["repeat_issue_count"] == 2
    assert kpis["repeat_issue_percentage"] == 2 / 3


def test_rca_engine_returns_results_when_repeat_issues_exist():
    rca = build_rca_recommendations(sample_data())

    assert not rca.empty
    assert "Sensor jam" in rca.iloc[0]["Problem"]
    assert rca.iloc[0]["Priority"] in {"High", "Medium", "Low"}
