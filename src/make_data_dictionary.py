"""Generate docs/data_dictionary.md for the processed tables.

Types and blank percentages are read from the data, so they stay accurate when
the pipeline changes. Descriptions, sources and decision references come from
COLUMNS below; any column without a description is marked TODO.
Decision IDs (DE-xx) refer to DECISION_LOG.md.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.config import DATA_PROCESSED as P, ROOT

OUT = ROOT / "docs" / "data_dictionary.md"

# column: (description, source, decision)
COLUMNS = {
    # Appointment (ledger)
    "appointment_id": ("Unique appointment ID. One row per appointment; exact duplicates removed.", "ledger", "DE-01"),
    "specialty": ("Clinical department.", "ledger", ""),
    "booking_channel": ("How the appointment was booked: Mobile_App, WhatsApp_Bot, Call_Center, Walk_In.", "ledger", ""),
    "appointment_status": ("Outcome: Completed, No_Show, Left_Without_Seen. No cancelled status exists in the data.", "ledger", ""),
    "clinic_code": ("Clinic ID, upper case (e.g. CLN-LAG-01).", "ledger", "DE-02"),
    "patient_id": ("Patient ID.", "ledger", ""),
    "distance_km": ("Estimated travel distance to the clinic (km), recorded per visit.", "ledger", "DE-16"),
    "insurance_plan": ("Coverage plan: HMO_Corporate, HMO_Retail, National_Health_Scheme, Self_Pay_Cash, or Unknown where blank.", "ledger", "DE-06"),
    "scheduled_local": ("Scheduled date and time, local clinic time.", "ledger", "DE-03, DE-08"),
    "checkin_local": ("Check-in time, local clinic time. Blank for no-shows.", "ledger", "DE-08"),
    "consult_start_local": ("Consultation start, local clinic time. Blank for no-shows and walkouts.", "ledger", "DE-08"),
    "consult_end_local": ("Consultation end, local clinic time. Blank for no-shows and walkouts.", "ledger", "DE-08"),
    "scheduled_utc": ("Scheduled date and time in UTC.", "derived", "DE-08"),
    "checkin_utc": ("Check-in time in UTC.", "derived", "DE-08"),
    "consult_start_utc": ("Consultation start in UTC.", "derived", "DE-08"),
    "consult_end_utc": ("Consultation end in UTC.", "derived", "DE-08"),
    "shift_window": ("Shift of the scheduled time (local): Morning_07_13 or Afternoon_13_19.", "derived", "DE-08"),
    "roster_date": ("Scheduled date (local, YYYY-MM-DD); used to join the roster.", "derived", ""),
    # Patient
    "birth_year": ("Patient birth year. Conflicts between visits resolved by most common value.", "patients", "DE-05"),
    "gender": ("Patient gender: F, M or Unknown.", "patients", "DE-04, DE-05"),
    # Clinic
    "city": ("Clinic city.", "clinics", ""),
    "country": ("Clinic country, added from city.", "clinics", "DE-09"),
    "timezone": ("Clinic time zone (e.g. Africa/Lagos), added from city.", "clinics", "DE-08"),
    "branch_tier": ("Clinic tier: Urban_Flagship, Suburban_Satellite, Diagnostic_Center.", "clinics", ""),
    "consultation_rooms": ("Number of active consultation rooms at the clinic.", "clinics", ""),
    # Roster
    "roster_active_doctors": ("Doctors on duty for the clinic, date and shift of the appointment.", "roster", ""),
    "roster_active_nurses": ("Nurses on duty for the clinic, date and shift of the appointment.", "roster", ""),
    "roster_system_outage_mins": ("EHR system downtime (minutes) during that shift.", "roster", ""),
    # SMS
    "sms_patient_ref": ("Patient reference in the SMS file (matches patient_id 100%).", "sms_reminder_dispatch.csv", "DE-07"),
    "sms_channel": ("Messaging gateway: SMS_Fallback, SMS_Gateway_A, WhatsApp_Official.", "sms_reminder_dispatch.csv", ""),
    "sms_lead_time_hours": ("Hours before the appointment the reminder was sent: 2, 12, 24, 48 or 72.", "sms_reminder_dispatch.csv", ""),
    "sms_delivery_state": ("Delivery status: Delivered, Failed_DND, Undelivered.", "sms_reminder_dispatch.csv", ""),
    "sms_patient_response": ("Reply: CONFIRMED, NO_REPLY, RESCHEDULE_REQ. Blank means no response recorded.", "sms_reminder_dispatch.csv", "DE-13"),
    "has_sms": ("True if the appointment has an SMS reminder record (16% of appointments).", "derived", "DE-12"),
    # Lab
    "lab_order_id": ("Diagnostic lab order ID.", "diagnostic_lab_turnaround.csv", "DE-10"),
    "lab_facility_code": ("Clinic code on the lab order (matches clinic_code 100%).", "diagnostic_lab_turnaround.csv", ""),
    "lab_panel_type": ("Test panel: Hematology_CBC, Lipid_Metabolic, Malaria_Rapid_Panel, PCR_Molecular, XRay_Ultrasound.", "diagnostic_lab_turnaround.csv", ""),
    "lab_analyzer_downtime": ("Equipment downtime during the test: 1 = yes, 0 = no.", "diagnostic_lab_turnaround.csv", ""),
    "lab_sample_collected_local": ("Sample collection time, local clinic time.", "diagnostic_lab_turnaround.csv", ""),
    "lab_result_ready_local": ("Result release time, local clinic time.", "diagnostic_lab_turnaround.csv", ""),
    "lab_turnaround_hours": ("Result ready minus sample collected, in hours.", "derived", ""),
    "has_lab": ("True if the appointment has a lab order (7.2% of appointments).", "derived", ""),
    # HMO
    "hmo_claim_ref": ("HMO claim reference.", "hmo_claims_rejections.csv", ""),
    "hmo_tier": ("HMO plan tier: HMO_Corporate or HMO_Retail (matches insurance_plan 100%).", "hmo_claims_rejections.csv", ""),
    "hmo_claim_status": ("Claim outcome: Approved, Pending_Code, Rejected_Eligibility.", "hmo_claims_rejections.csv", ""),
    "hmo_preauth_delay_mins": ("Front-desk pre-authorisation wait, in minutes.", "hmo_claims_rejections.csv", ""),
    "has_hmo_claim": ("True if the appointment has an HMO claim (3.8% of appointments).", "derived", ""),
    # Derived
    "is_no_show": ("True if appointment_status is No_Show.", "derived", ""),
    "is_left_without_seen": ("True if appointment_status is Left_Without_Seen. Use this for walkout analysis.", "derived", "DE-17"),
    "age_at_visit": ("Scheduled year minus birth year.", "derived", ""),
    "wait_minutes": ("Consultation start minus check-in (UTC), in minutes. Blank where invalid.", "derived", "DE-14"),
    "is_wait_time_invalid": ("True where consultation started before check-in (19,817 visits); wait_minutes is blank for these.", "derived", "DE-14"),
    "consult_minutes": ("Consultation end minus start, in minutes.", "derived", ""),
    "arrival_vs_scheduled_minutes": ("Check-in minus scheduled time, in minutes. Negative means the patient arrived early.", "derived", ""),
    "scheduled_weekday": ("Day of the week of the scheduled time (local).", "derived", ""),
    "scheduled_hour": ("Hour of the scheduled time (local, 7 to 18).", "derived", ""),
    "scheduled_month": ("Month of the scheduled time (YYYY-MM).", "derived", ""),
    # Kiosk (summarised per appointment)
    "kiosk_checkin_ok": ("True if the appointment has a KIOSK_CHECKIN_OK event.", "triage_kiosk_events.jsonl", "DE-17"),
    "kiosk_vitals_captured": ("True if the appointment has a VITALS_CAPTURED event.", "triage_kiosk_events.jsonl", "DE-17"),
    "kiosk_queue_threshold_breach": ("True if the appointment has a QUEUE_THRESHOLD_BREACH event.", "triage_kiosk_events.jsonl", "DE-17"),
    "kiosk_hmo_verification_hold": ("True if the appointment has an HMO_VERIFICATION_HOLD event.", "triage_kiosk_events.jsonl", "DE-17"),
    "kiosk_lwbs_exit_detected": ("True if the kiosk detected a walkout. Catches only 15% of walkouts; use is_left_without_seen instead.", "triage_kiosk_events.jsonl", "DE-17"),
    "kiosk_max_queue_depth_at_checkin": ("Highest queue depth recorded at check-in (2 to 47).", "triage_kiosk_events.jsonl", "DE-17"),
    "kiosk_max_triage_acuity": ("Highest triage acuity recorded (1 to 4).", "triage_kiosk_events.jsonl", "DE-17"),
    "kiosk_event_count": ("Number of kiosk events for the appointment.", "triage_kiosk_events.jsonl", "DE-17"),
    # Kiosk events table (one row per event)
    "event_id": ("Unique kiosk event ID.", "triage_kiosk_events.jsonl", ""),
    "event_type": ("Event type: KIOSK_CHECKIN_OK, VITALS_CAPTURED, QUEUE_THRESHOLD_BREACH, HMO_VERIFICATION_HOLD, LWBS_EXIT_DETECTED.", "triage_kiosk_events.jsonl", ""),
    "tz_offset_hours": ("Clinic UTC offset recorded by the kiosk, in hours (fixed per clinic).", "triage_kiosk_events.jsonl", "DE-08"),
    "queue_depth_at_checkin": ("Queue depth when the patient checked in.", "triage_kiosk_events.jsonl", "DE-17"),
    "triage_acuity": ("Triage acuity level, 1 to 4.", "triage_kiosk_events.jsonl", "DE-17"),
    "has_metadata": ("True if the event had a metadata object (95%).", "triage_kiosk_events.jsonl", "DE-17"),
    "appt_date": ("Local calendar date of the appointment, used to join external data.", "derived", "DE-18"),
    "is_public_holiday": ("True if the appointment date is a public holiday in the clinic's country. Eid dates are estimated, as they follow the lunar calendar.", "Python holidays package", "DE-18"),
    "holiday_name": ("Name of the public holiday, if any, in the package's default language for each country (e.g. Arabic for Egypt and Morocco). Blank on non-holidays. Eid dates are estimated, as they follow the lunar calendar.", "Python holidays package", "DE-18"),
    "temp_max_c": ("Maximum temperature in the clinic's city that day (°C).", "Open-Meteo", "DE-18"),
    "temp_min_c": ("Minimum temperature in the clinic's city that day (°C).", "Open-Meteo", "DE-18"),
    "rain_mm": ("Total rainfall in the clinic's city that day (mm).", "Open-Meteo", "DE-18"),
    "is_rainy_day": ("True if rainfall was 1 mm or more.", "Open-Meteo", "DE-18"),
}

# Descriptions that differ by table: (table, column): (description, source, decision)
OVERRIDES = {
    ("kiosk_events", "appointment_id"): ("Appointment the event belongs to; links to analysis_dataset.appointment_id.", "triage_kiosk_events.jsonl", "DE-07"),
    ("kiosk_events", "clinic_code"): ("Clinic code from the event's metadata, upper case. Blank where metadata is missing.", "triage_kiosk_events.jsonl", "DE-02, DE-17"),
    ("patients", "patient_id"): ("Unique patient ID; one row per patient.", "ledger", "DE-16"),
    ("clinics", "clinic_code"): ("Unique clinic ID, upper case; one row per clinic.", "ledger", "DE-02, DE-16"),
}

TABLES = [
    ("analysis_dataset", "One row per appointment. The main table for analysis and the app.", "appointment_id"),
    ("appointments", "One row per appointment: the normalised ledger without patient and clinic details.", "appointment_id"),
    ("patients", "One row per patient.", "patient_id"),
    ("clinics", "One row per clinic.", "clinic_code"),
    ("kiosk_events", "One row per kiosk event, before summarising per appointment.", "event_id"),
]


def describe_table(name, note, key):
    df = pd.read_parquet(P / f"{name}.parquet")
    lines = [f"## {name}", "",
             f"{note} Rows: {len(df):,}. Key: `{key}`. File: `data/processed/{name}.parquet`.", "",
             "| Column | Type | Blank % | Description | Source | Decision |",
             "| --- | --- | --- | --- | --- | --- |"]
    todo = 0
    for col in df.columns:
        desc, src, dec = OVERRIDES.get((name, col), COLUMNS.get(col, ("TODO: describe", "", "")))
        todo += desc.startswith("TODO")
        lines.append(f"| `{col}` | {df[col].dtype} | {df[col].isna().mean() * 100:.1f}% | {desc} | {src} | {dec} |")
    return lines + [""], todo


def main():
    r = ["# Data dictionary", "",
         "Describes the tables produced by the pipeline (`src/clean.py`, `src/normalise.py`, "
         "`src/parse_kiosk_events.py`, `src/build_dataset.py`). The raw source columns are described in the "
         "provided Healthcare data dictionary; this covers the cleaned, renamed and derived columns. "
         "Decision IDs refer to `DECISION_LOG.md`.", "",
         "Generated by `python src/make_data_dictionary.py`; types and blank percentages are read from the data.", "",
         "**Load the main table:** `pd.read_parquet(\"data/processed/analysis_dataset.parquet\")`", "",
         "**Notes**", "",
         "- `*_local` columns are local clinic time; use them for time-of-day analysis. `*_utc` columns are for comparing across clinics.",
         "- Blank in SMS, lab, HMO or kiosk columns means the appointment has no record in that source, not a missing value.",
         "- Walkouts: use `is_left_without_seen`. Invalid wait times: filter with `is_wait_time_invalid`.", ""]
    total_todo = 0
    for name, note, key in TABLES:
        if (P / f"{name}.parquet").exists():
            lines, todo = describe_table(name, note, key)
            r += lines
            total_todo += todo
        else:
            r += [f"## {name}", "", f"Not found: `data/processed/{name}.parquet`. Run the pipeline first.", ""]
    OUT.write_text("\n".join(r), encoding="utf-8")
    print(f"Written: {OUT}")
    print(f"Columns still marked TODO: {total_todo}")


if __name__ == "__main__":
    main()