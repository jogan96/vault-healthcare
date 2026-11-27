"""Explore healthcare_core.db: tables, columns, row counts, nulls and key checks.

Writes docs/schema_overview.md. Only counts, ranges and category values are
written (never patient-level rows), so the output is safe to commit.
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.config import DB_PATH, ROOT

OUT = ROOT / "docs" / "schema_overview.md"
MAX_CATEGORIES = 12


def describe(name, s):
    """Short summary of a column without exposing individual records."""
    distinct = s.nunique(dropna=True)
    if "id" in name.lower() or name.lower().endswith("_ref"):
        return "(identifier, not shown)"
    if distinct <= MAX_CATEGORIES:
        return ", ".join(sorted(map(str, s.dropna().unique())))
    try:
        return f"min {s.min()} / max {s.max()}"
    except TypeError:
        return "(mixed types)"


def conflicts(df, key, attrs):
    """Count keys whose attribute values disagree across rows."""
    n = df.groupby(key)[attrs].nunique(dropna=True)
    return int((n > 1).any(axis=1).sum())


def main():
    con = sqlite3.connect(DB_PATH)
    tables = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name", con
    )["name"].tolist()
    frames = {}
    lines = ["# healthcare_core.db: schema overview", "",
             f"Tables: {', '.join(tables)}", ""]

    for table in tables:
        df = pd.read_sql(f'SELECT * FROM "{table}"', con)
        frames[table] = df
        info = pd.read_sql(f'PRAGMA table_info("{table}")', con)
        lines += [f"## {table}", "", f"Rows: {len(df):,}", "",
                  "| Column | SQLite type | Nulls | Null % | Distinct | Values or range |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for _, col in info.iterrows():
            s = df[col["name"]]
            nulls = int(s.isna().sum())
            pct = 100 * nulls / len(df) if len(df) else 0
            lines.append(f"| {col['name']} | {col['type'] or '-'} | {nulls:,} | {pct:.1f}% "
                         f"| {s.nunique(dropna=True):,} | {describe(col['name'], s)} |")
        lines.append("")

    lines += ["## Key checks", ""]
    try:
        led = frames["raw_encounter_ledger"]
        lines += [
            f"- appointment_id duplicates: {int(led['appointment_id'].duplicated().sum()):,} (0 = valid primary key)",
            f"- distinct patients: {led['patient_id'].nunique():,}",
            f"- patients with conflicting birth_year/gender across visits: {conflicts(led, 'patient_id', ['birth_year', 'gender']):,}",
            f"- clinics with conflicting city/tier/rooms across visits: {conflicts(led, 'clinic_code', ['city', 'branch_tier', 'consultation_rooms']):,}",
            f"- cities: {', '.join(sorted(map(str, led['city'].dropna().unique())))}",
            f"- scheduled_timestamp range: {led['scheduled_timestamp'].min()} to {led['scheduled_timestamp'].max()}",
        ]
        ros = frames["clinic_capacity_roster"]
        lines += [
            f"- roster duplicates on (roster_date, clinic_code, shift_window): {int(ros.duplicated(['roster_date', 'clinic_code', 'shift_window']).sum()):,}",
            f"- clinic codes in roster but not ledger: {sorted(set(ros['clinic_code']) - set(led['clinic_code']))}",
            f"- clinic codes in ledger but not roster: {sorted(set(led['clinic_code']) - set(ros['clinic_code']))}",
            f"- roster_date range: {ros['roster_date'].min()} to {ros['roster_date'].max()}",
        ]
    except KeyError as e:
        lines.append(f"- Key checks stopped: column or table {e} not found. Check the names above.")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Written: {OUT}")


if __name__ == "__main__":
    main()