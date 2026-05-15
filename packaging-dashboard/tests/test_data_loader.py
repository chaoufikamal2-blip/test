from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from data_loader import REQUIRED_PACKAGING_COLUMNS, inspect_workbook, load_action_plan, load_packaging_data, validate_packaging_data


def _write_workbook(path: Path) -> None:
    packaging = pd.DataFrame(
        {
            "Date": ["2026-01-01", None, "2026-01-03"],
            "N° OT": ["OT1", "OT2", "OT3"],
            "Shift": ["A", "B", "A"],
            "Machine / Zone": ["Line 1", None, "Line 2"],
            "Localisation": ["Pack", "Pack", "Pack"],
            "Demandeur": ["Prod", "Prod", "Prod"],
            "Type Intervention": ["Corrective", "Preventive", "Corrective"],
            "Start Time": ["08:00", "09:00", "10:00"],
            "End Time": ["09:00", "09:30", "11:00"],
            "Duration Min": [60, None, 90],
            "Intervenant(s)": ["Tech 1", "Tech 2", "Tech 1"],
            "Cause / Problem": ["Sensor jam", "PM", "Film issue"],
            "Intervention / Actions": ["Reset", "Check", "Adjust"],
            "Result / Commentaire": ["OK", "OK", "OK"],
            "Spare Parts / Réf": [None, None, "REF"],
            "Quantity": [0, 0, 1],
            "Status": ["Closed", "Open", "Follow-up"],
            "Repeat Issue": ["Yes", "No", "Yes"],
            "Month": ["2026-01", "2026-01", "2026-01"],
            "ISO Week": [1, 1, 1],
        }
    )
    action = pd.DataFrame(
        {
            "Problem": ["Sensor jam"],
            "Root Cause": ["Sensor dirty"],
            "Corrective Action": ["Clean sensor"],
            "Owner": ["Maintenance"],
            "Deadline": ["2026-01-10"],
            "Status": ["Open"],
            "Result / Verification": ["Pending"],
            "Effectiveness": ["TBD"],
            "Link to Data": ["OT1"],
        }
    )
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame().to_excel(writer, sheet_name="Dashboard", index=False)
        packaging.to_excel(writer, sheet_name="Packaging_Data", index=False)
        action.to_excel(writer, sheet_name="Action_Plan", index=False)
        pd.DataFrame().to_excel(writer, sheet_name="Calculations", index=False)
        pd.DataFrame().to_excel(writer, sheet_name="Lists", index=False)


def test_data_loading_works_and_required_columns_exist(tmp_path):
    workbook = tmp_path / "packaging.xlsx"
    _write_workbook(workbook)

    structure = inspect_workbook(workbook)
    data = load_packaging_data(workbook)
    action_plan = load_action_plan(workbook)

    assert structure.sheets == ["Dashboard", "Packaging_Data", "Action_Plan", "Calculations", "Lists"]
    assert set(REQUIRED_PACKAGING_COLUMNS).issubset(data.columns)
    assert pd.api.types.is_datetime64_any_dtype(data["Date"])
    assert pd.api.types.is_numeric_dtype(data["Duration Min"])
    assert len(action_plan) == 1


def test_validation_catches_missing_duration_and_missing_machine(tmp_path):
    workbook = tmp_path / "packaging.xlsx"
    _write_workbook(workbook)
    data = load_packaging_data(workbook)

    validation = validate_packaging_data(data)

    assert "Missing Duration Min" in validation["Error type"].tolist()
    assert "Missing Machine / Zone" in validation["Error type"].tolist()
