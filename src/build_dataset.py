"""Build the analysis-ready dataset: one row per appointment.

Joins appointments with patients, clinics, the capacity roster, SMS reminders,
lab orders and HMO claims, plus kiosk events, public holidays and daily weather
if their files exist. Saves data/processed/analysis_dataset.parquet and writes
docs/build_report.md (counts only, no patient-level rows).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.config import DATA_EXTERNAL, DATA_PROCESSED as P, ROOT

OUT = ROOT / "docs" / "build_report.md"
HOLIDAYS_CSV = DATA_EXTERNAL / "holidays.csv"
WEATHER_CSV = DATA_EXTERNAL / "weather.csv"
DATE_COL = "roster_date"  # local appointment date, used to join external data


def as_text(df, cols):
    for c in cols:
        df[c] = df[c].astype(str)
    return df


def prep_sms():
    sms = pd.read_parquet(P / "ingested_sms_reminders.parquet").rename(columns={
        "appt_ref": "appointment_id", "patient_ref": "sms_patient_ref", "channel_used": "sms_channel",
        "lead_time_hours": "sms_lead_time_hours", "delivery_state": "sms_delivery_state",
        "patient_response": "sms_patient_response"})
    sms["sms_lead_time_hours"] = pd.to_numeric(sms["sms_lead_time_hours"], errors="coerce")
    sms["has_sms"] = True
    return sms


def prep_lab():
    lab = pd.read_parquet(P / "ingested_lab_turnaround.parquet").rename(columns={
        "encounter_id": "appointment_id", "facility_code": "lab_facility_code",
        "panel_type": "lab_panel_type", "analyzer_downtime": "lab_analyzer_downtime"})
    lab["lab_sample_collected_local"] = pd.to_datetime(lab.pop("sample_collected_ts"), format="ISO8601", errors="coerce")
    lab["lab_result_ready_local"] = pd.to_datetime(lab.pop("result_ready_ts"), format="ISO8601", errors="coerce")
    lab["lab_turnaround_hours"] = (lab["lab_result_ready_local"] - lab["lab_sample_collected_local"]).dt.total_seconds() / 3600
    lab["lab_analyzer_downtime"] = pd.to_numeric(lab["lab_analyzer_downtime"], errors="coerce").astype("Int64")
    lab["has_lab"] = True
    return lab


def prep_hmo():
    hmo = pd.read_parquet(P / "ingested_hmo_claims.parquet").rename(columns={
        "visit_id": "appointment_id", "claim_ref": "hmo_claim_ref", "claim_status": "hmo_claim_status"})
    hmo["hmo_preauth_delay_mins"] = pd.to_numeric(hmo.pop("preauth_delay_mins"), errors="coerce")
    hmo["has_hmo_claim"] = True
    return hmo


def prep_kiosk():
    """Summarise kiosk events to one row per appointment, if the kiosk table exists."""
    path = P / "kiosk_events.parquet"
    if not path.exists():
        return None, "not available yet (data/processed/kiosk_events.parquet not found); skipped"
    k = pd.read_parquet(path)
    if not {"appointment_id", "event_type"} <= set(k.columns):
        return None, "file found but missing appointment_id or event_type; skipped"
    k["appointment_id"] = k["appointment_id"].astype(str)
    agg = pd.crosstab(k["appointment_id"], k["event_type"]).gt(0)
    agg.columns = [f"kiosk_{str(c).lower().removeprefix('kiosk_')}" for c in agg.columns]
    for col in ["queue_depth_at_checkin", "triage_acuity"]:
        if col in k.columns:
            agg[f"kiosk_max_{col}"] = pd.to_numeric(k[col], errors="coerce").groupby(k["appointment_id"]).max()
    agg["kiosk_event_count"] = k.groupby("appointment_id").size()
    return agg.reset_index(), f"joined ({len(k):,} events summarised to {len(agg):,} appointments)"


def prep_holidays():
    """Public holidays, one row per country and date (made by src/get_holidays.py)."""
    if not HOLIDAYS_CSV.exists():
        print("No holidays.csv - skipping holidays")
        return None
    h = pd.read_csv(HOLIDAYS_CSV, parse_dates=["date"])
    # Two holidays can fall on the same day: combine them into one row per country and date
    h = h.groupby(["country", "date"], as_index=False)["holiday_name"].agg("; ".join)
    h["is_public_holiday"] = True
    return h


def prep_weather():
    """Daily weather, one row per city and date (made by src/get_weather.py)."""
    if not WEATHER_CSV.exists():
        print("No weather.csv - skipping weather")
        return None
    w = pd.read_csv(WEATHER_CSV, parse_dates=["date"])
    return w[["city", "date", "temp_max_c", "temp_min_c", "rain_mm", "is_rainy_day"]]


def main():
    appts = pd.read_parquet(P / "appointments.parquet")
    patients = pd.read_parquet(P / "patients.parquet")
    clinics = pd.read_parquet(P / "clinics.parquet")
    roster = pd.read_parquet(P / "clean_roster.parquet").rename(columns={
        "active_doctors": "roster_active_doctors", "active_nurses": "roster_active_nurses",
        "system_outage_mins": "roster_system_outage_mins"})
    n = len(appts)

    as_text(appts, ["appointment_id", "patient_id", "clinic_code", "roster_date", "shift_window"])
    as_text(patients, ["patient_id"])
    as_text(clinics, ["clinic_code"])
    as_text(roster, ["clinic_code", "roster_date", "shift_window"])

    df = appts.merge(patients, on="patient_id", how="left", validate="many_to_one")
    df = df.merge(clinics, on="clinic_code", how="left", validate="many_to_one")
    df = df.merge(roster, on=["clinic_code", "roster_date", "shift_window"], how="left", validate="many_to_one")

    for part in (prep_sms(), prep_lab(), prep_hmo()):
        part["appointment_id"] = part["appointment_id"].astype(str)
        df = df.merge(part, on="appointment_id", how="left", validate="one_to_one")
    kiosk, kiosk_note = prep_kiosk()
    if kiosk is not None:
        df = df.merge(kiosk, on="appointment_id", how="left", validate="one_to_one")
    for flag in ["has_sms", "has_lab", "has_hmo_claim"]:
        df[flag] = df[flag].eq(True)

    # Derived columns
    status = df["appointment_status"].astype(str)
    df["is_no_show"] = status.eq("No_Show")
    df["is_left_without_seen"] = status.eq("Left_Without_Seen")
    df["age_at_visit"] = df["scheduled_local"].dt.year - pd.to_numeric(df["birth_year"], errors="coerce")
    df["wait_minutes"] = (df["consult_start_utc"] - df["checkin_utc"]).dt.total_seconds() / 60
    df["is_wait_time_invalid"] = df["wait_minutes"] < 0
    df.loc[df["is_wait_time_invalid"], "wait_minutes"] = float("nan")
    df["consult_minutes"] = (df["consult_end_utc"] - df["consult_start_utc"]).dt.total_seconds() / 60
    df["arrival_vs_scheduled_minutes"] = (df["checkin_utc"] - df["scheduled_utc"]).dt.total_seconds() / 60
    df["scheduled_weekday"] = df["scheduled_local"].dt.day_name()
    df["scheduled_hour"] = df["scheduled_local"].dt.hour
    df["scheduled_month"] = df["scheduled_local"].dt.to_period("M").astype(str)

    # External data: public holidays (by country) and weather (by city), on the local appointment date
    df["appt_date"] = pd.to_datetime(df[DATE_COL]).dt.normalize()

    hol_note = "not added (no holidays.csv)"
    h = prep_holidays()
    if h is not None:
        df = df.merge(h, left_on=["country", "appt_date"], right_on=["country", "date"],
                      how="left", validate="many_to_one").drop(columns="date")
        df["is_public_holiday"] = df["is_public_holiday"].fillna(False).astype(bool)
        hol_note = f"{df['is_public_holiday'].mean() * 100:.1f}% of appointments fall on a public holiday"
        print(f"Holiday appointments: {df['is_public_holiday'].sum():,}")

    wx_note = "not added (no weather.csv)"
    w = prep_weather()
    if w is not None:
        df = df.merge(w, left_on=["city", "appt_date"], right_on=["city", "date"],
                      how="left", validate="many_to_one").drop(columns="date")
        wx_note = f"{df['rain_mm'].notna().mean() * 100:.1f}% of appointments matched"
        print(f"Weather matched: {df['rain_mm'].notna().mean():.1%}")

    if len(df) != n:
        raise ValueError(f"Row count changed from {n:,} to {len(df):,}; a join duplicated rows")

    sms_rows = df[df["has_sms"]]
    lab_rows = df[df["has_lab"]]
    hmo_rows = df[df["has_hmo_claim"]]
    blank_resp = sms_rows.loc[sms_rows["sms_patient_response"].isna(), "sms_delivery_state"].value_counts().to_dict()
    r = ["# Build report", "", "Generated by `python src/build_dataset.py`. Counts only, no patient-level rows.", "",
         f"- Rows: {len(df):,} (one per appointment)", f"- Columns: {len(df.columns)}", "",
         "## Join coverage", "",
         f"- Roster shift matched: {df['roster_active_doctors'].notna().mean() * 100:.1f}%",
         f"- SMS reminder: {df['has_sms'].mean() * 100:.1f}%",
         f"- Lab order: {df['has_lab'].mean() * 100:.1f}%",
         f"- HMO claim: {df['has_hmo_claim'].mean() * 100:.1f}%",
         f"- Kiosk events: {kiosk_note}",
         f"- Public holidays: {hol_note}",
         f"- Weather: {wx_note}", "",
         "## Reconciliation checks", "",
         f"- SMS patient_ref matches the appointment's patient_id: {(sms_rows['sms_patient_ref'] == sms_rows['patient_id']).mean() * 100:.1f}%",
         f"- Lab facility_code matches the appointment's clinic_code: {(lab_rows['lab_facility_code'] == lab_rows['clinic_code']).mean() * 100:.1f}%",
         f"- HMO claims where hmo_tier differs from insurance_plan: {int((hmo_rows['hmo_tier'] != hmo_rows['insurance_plan'].astype(str)).sum()):,}",
         f"- Blank SMS responses by delivery state: {blank_resp}",
         f"- Negative lab turnaround (result before sample): {int((df['lab_turnaround_hours'] < 0).sum()):,}",
         f"- Negative wait times (consult before check-in) blanked and flagged: {int(df['is_wait_time_invalid'].sum()):,}", "",
         "## Columns", "", ", ".join(df.columns)]

    df.to_parquet(P / "analysis_dataset.parquet", index=False)
    OUT.write_text("\n".join(r), encoding="utf-8")
    print(f"Analysis dataset: {len(df):,} rows, {len(df.columns)} columns")
    print(f"Written: {OUT}")


if __name__ == "__main__":
    main()