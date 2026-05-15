# Packaging Performance & RCA Dashboard

A professional Streamlit dashboard for packaging maintenance performance, downtime KPI tracking, RCA focus, action-plan follow-up, data-quality checks, and Excel reporting.

## Project objective

This project reads the Excel workbook `Packaging_Performance_RCA_Dashboard_Kamal(1).xlsx`, especially the `Packaging_Data` and `Action_Plan` sheets, then transforms intervention history into an action-oriented management dashboard.

The dashboard supports:

- Executive KPI cards.
- Performance trend and Pareto charts.
- Repeat-issue and duration-loss analysis.
- Automatic RCA recommendations.
- Action-plan visibility with overdue detection.
- Data-quality validation.
- Excel export for cleaned data, KPI summary, RCA action plan, and full executive reporting.

## Expected workbook location

Place the source workbook here:

```text
data/Packaging_Performance_RCA_Dashboard_Kamal(1).xlsx
```

The app never needs to overwrite the raw workbook. If the file is stored elsewhere, enter the full path in the sidebar when the app starts.

## Workbook sheets

The app expects these sheets when available:

1. `Dashboard`
2. `Packaging_Data`
3. `Action_Plan`
4. `Calculations`
5. `Lists`

The main raw data source is `Packaging_Data`.

## Installation

```bash
cd packaging-dashboard
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```


## Quick preview

You have two preview options before connecting the real workbook:

1. Open the static mockup in a browser:

```bash
xdg-open preview/index.html
```

2. Run the Streamlit app without the Excel file. If `data/Packaging_Performance_RCA_Dashboard_Kamal(1).xlsx` is missing, the app automatically switches to built-in demo data so you can preview filters, KPI cards, charts, RCA recommendations, action-plan tables, and export buttons:

```bash
streamlit run src/app.py
```

## Run the dashboard

```bash
streamlit run src/app.py
```

## Run tests

```bash
pytest
```

## Main KPIs explained

- **Total Records**: number of intervention rows after filters.
- **Total Hours**: sum of `Duration Min` divided by 60.
- **Average Duration**: average `Duration Min` per intervention.
- **Corrective Records**: interventions whose type contains `correct`.
- **Preventive Records**: interventions whose type contains `prevent`.
- **Follow-up/Open**: statuses that indicate open, pending, in-progress, or follow-up work.
- **Closure Rate**: closed records divided by total records.
- **Repeat Issues**: rows where `Repeat Issue` is yes-like (`Yes`, `Oui`, `Y`, `True`, or `1`).
- **Top Machine by Duration**: machine/zone with the highest summed duration.
- **Top Recurring Problem**: most frequent `Cause / Problem`.

## How to update Excel data

1. Update the workbook manually in Excel.
2. Keep the `Packaging_Data` sheet headers stable.
3. Save the workbook in the `data/` folder.
4. Refresh the Streamlit app.

Avoid deleting expected columns such as `Date`, `N° OT`, `Shift`, `Machine / Zone`, `Type Intervention`, `Duration Min`, `Cause / Problem`, `Status`, and `Repeat Issue`.

## Export reports

The dashboard includes download buttons for:

- Cleaned data Excel.
- KPI summary Excel.
- RCA action plan Excel.
- Full executive report Excel.

The full executive report includes:

- Executive Summary.
- KPI Summary.
- Machine Analysis.
- Repeat Issues.
- RCA Recommendations.
- Action Plan.
- Data Quality Checks.
- Cleaned Data.

## Data-quality checks

Validation detects:

- Missing `Date`.
- Missing `Machine / Zone`.
- Missing `Type Intervention`.
- Missing `Duration Min`.
- `Duration Min <= 0`.
- Invalid `Status`.
- Invalid `Repeat Issue`.
- Duplicate `N° OT` + `Date` + `Shift` rows.
- Missing `Cause / Problem` for corrective interventions.

## Project structure

```text
packaging-dashboard/
  data/
    .gitkeep
  src/
    app.py
    charts.py
    data_loader.py
    export_report.py
    kpi_engine.py
    rca_engine.py
  tests/
    test_data_loader.py
    test_kpi_engine.py
  AGENTS.md
  README.md
  requirements.txt
```

## Assumptions

- The real source workbook is not committed here and must be placed in `data/` before launching the app.
- Status labels may be English or French; the KPI logic recognizes common open/closed/follow-up terms.
- RCA recommendations are rule-based and intended as a management starting point, not a replacement for a formal 5-Why or fishbone workshop.
