"""Automatic root-cause-analysis recommendation engine."""

from __future__ import annotations

import re
from collections import Counter

import pandas as pd

CATEGORY_KEYWORDS = {
    "Machine": ["motor", "sensor", "convoyeur", "machine", "belt", "bearing", "jam", "breakdown", "seal"],
    "Method": ["procedure", "setting", "setup", "changeover", "method", "standard", "adjustment"],
    "Material": ["film", "carton", "label", "pack", "material", "quality", "matière", "bottle"],
    "Manpower": ["operator", "training", "human", "team", "skill", "manpower", "formation"],
    "Environment": ["dust", "temperature", "humidity", "water", "clean", "environment"],
    "Stock / Logistics": ["spare", "stock", "supplier", "delivery", "logistic", "réf", "part"],
    "BRC / 5S": ["5s", "brc", "hygiene", "audit", "safety", "cleaning"],
    "Utilities": ["air", "steam", "power", "electric", "utility", "pressure", "vacuum"],
}
STOPWORDS = {"the", "and", "for", "avec", "dans", "sur", "machine", "problem", "issue", "defaut", "défaut"}


def _is_repeat(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.lower().isin({"yes", "oui", "y", "true", "1"})


def categorize_issue(text: str) -> str:
    lowered = text.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return category
    return "Machine"


def _keywords(texts: pd.Series) -> list[str]:
    words: list[str] = []
    for text in texts.dropna().astype(str):
        words.extend(word for word in re.findall(r"[A-Za-zÀ-ÿ0-9]{3,}", text.lower()) if word not in STOPWORDS)
    return [word for word, _ in Counter(words).most_common(5)]


def build_rca_recommendations(df: pd.DataFrame, top_n: int = 8) -> pd.DataFrame:
    """Generate prioritized RCA recommendations from durations, repeat flags, and cause text."""
    if df.empty:
        return pd.DataFrame(columns=_columns())

    work = df.copy()
    if "Repeat Issue" not in work.columns:
        work["Repeat Issue"] = "No"
    if "Duration Min" not in work.columns:
        work["Duration Min"] = 0
    if "Cause / Problem" not in work.columns:
        work["Cause / Problem"] = "Unspecified problem"
    if "Machine / Zone" not in work.columns:
        work["Machine / Zone"] = "Unspecified area"

    repeated = work[_is_repeat(work["Repeat Issue"])]
    priority_source = repeated if not repeated.empty else work
    grouped = (
        priority_source.groupby(["Machine / Zone", "Cause / Problem"], dropna=False)
        .agg(Records=("Cause / Problem", "size"), Total_Duration_Min=("Duration Min", "sum"))
        .reset_index()
        .sort_values(["Records", "Total_Duration_Min"], ascending=False)
        .head(top_n)
    )

    top_machines = set(work.groupby("Machine / Zone")["Duration Min"].sum().sort_values(ascending=False).head(5).index)
    rows: list[dict[str, object]] = []
    for _, row in grouped.iterrows():
        machine = str(row["Machine / Zone"])
        problem = str(row["Cause / Problem"] or "Unspecified problem")
        related = work[(work["Machine / Zone"].astype(str) == machine) & (work["Cause / Problem"].astype(str) == problem)]
        keywords = ", ".join(_keywords(related["Cause / Problem"])) or "recurring symptom"
        category = categorize_issue(problem)
        records = int(row["Records"])
        duration = float(row["Total_Duration_Min"])
        priority = "High" if records >= 2 or duration >= 120 or machine in top_machines else "Medium"
        if records == 1 and duration < 60:
            priority = "Low"
        rows.append(
            {
                "Problem": f"{machine}: {problem}",
                "Category": category,
                "Evidence from data": f"{records} record(s), {duration:.0f} min loss, keywords: {keywords}",
                "Probable root cause": _root_cause(category),
                "Recommended corrective action": _corrective_action(category),
                "Priority": priority,
                "Owner suggestion": _owner(category),
                "Verification method": "Verify recurrence and downtime trend during the next 2-4 production weeks.",
                "Expected result": "Reduced repeat interventions, shorter downtime, and stable packaging performance.",
            }
        )
    return pd.DataFrame(rows, columns=_columns())


def _root_cause(category: str) -> str:
    return {
        "Machine": "Component wear, weak preventive maintenance, or unstable machine setting.",
        "Method": "Work standard or setup method not robust enough across shifts.",
        "Material": "Packaging material variability or supplier quality issue.",
        "Manpower": "Skill gap, communication issue, or insufficient operator standard work.",
        "Environment": "Operating environment is influencing equipment reliability or hygiene.",
        "Stock / Logistics": "Spare-part availability, reference control, or logistics delay.",
        "BRC / 5S": "Housekeeping, hygiene, or audit-readiness standard is not sustained.",
        "Utilities": "Utility supply instability affecting machine performance.",
    }.get(category, "Recurring operational condition requires structured 5-Why review.")


def _corrective_action(category: str) -> str:
    return {
        "Machine": "Perform focused inspection, replace worn parts, and update preventive checklist frequency.",
        "Method": "Standardize settings/changeover method and audit adherence by shift.",
        "Material": "Open supplier/material quality review and define acceptance criteria.",
        "Manpower": "Refresh operator training and add visual one-point lesson at the line.",
        "Environment": "Remove environmental source and add routine verification to 5S checks.",
        "Stock / Logistics": "Set min/max stock for critical references and validate reorder process.",
        "BRC / 5S": "Run 5S/BRC corrective action and assign weekly verification ownership.",
        "Utilities": "Check utility pressure/quality trend and define escalation threshold.",
    }.get(category, "Launch 5-Why RCA and convert findings into a tracked action plan.")


def _owner(category: str) -> str:
    return {
        "Machine": "Maintenance Lead",
        "Method": "Production Supervisor",
        "Material": "Quality / Supply Chain",
        "Manpower": "Production Manager",
        "Environment": "HSE / Production",
        "Stock / Logistics": "Storekeeper / Planner",
        "BRC / 5S": "Quality Manager",
        "Utilities": "Utilities Technician",
    }.get(category, "Packaging Manager")


def _columns() -> list[str]:
    return [
        "Problem",
        "Category",
        "Evidence from data",
        "Probable root cause",
        "Recommended corrective action",
        "Priority",
        "Owner suggestion",
        "Verification method",
        "Expected result",
    ]
