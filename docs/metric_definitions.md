# Metric Definitions

**Status:** DRAFT for sign-off. Judgment calls are logged in `DECISION_LOG.md` (Section 2) and limitations in Section 4.

## Summary of metrics

| # | Metric | Definition | Formula | Main source |
| --- | --- | --- | --- | --- |
| 1 | **No-Show Rate** (primary) | Share of booked appointments where the patient never attended. Working measure of the brief's "unnotified no-shows or last-minute cancellations". | `count(No_Show) / count(booked appointments)` | Ledger |
| 2 | **Walkout Rate** | Share of checked-in patients who left before seeing a clinician. | `count(Left_Without_Seen) / count(checked-in patients)` | Ledger, kiosk |
| 3 | **Reminder Reschedule Rate** | Share of delivered reminders answered with a reschedule request. A reminder-based signal, not a cancellation measure. | `count(RESCHEDULE_REQ) / count(Delivered reminders)` | SMS file |
| 4 | **Wait Time** | Minutes from check-in to consultation start. | `consult_start - checkin` | Ledger |
| 5 | **Lab Turnaround (TAT)** | Minutes from specimen collection to result release. | `result_ready_ts - sample_collected_ts` | Lab file |
| 6 | **Utilisation** | Share of available specialist time spent in consultations. | `consult minutes / (active_doctors x (360 - system_outage_mins))` | Ledger, roster |
| 7 | **Capacity Lost to No-Shows** | Specialist hours idled by no-shows. | `count(No_Show) x median consult minutes / 60` | Ledger |

## Standing rules (apply to every metric)

1. **Deduplicate on `appointment_id`.** The ledger has 2,030,000 rows but 2,000,000 distinct IDs. First check whether duplicate rows are exact copies. If they conflict, keep the row with the most non-null timestamps and log the number of conflicts.
2. **Upper-case `clinic_code`** (and the lab file's `facility_code`) so it joins to the roster: 12 clinics, not 24.
3. **`scheduled_timestamp` mixes two formats in the same column:** `YYYY-MM-DD HH:MM:SS` (most rows) and `DD/MM/YYYY HH:MM` (some rows). Parse each row by its pattern. Never apply one format, or `dayfirst=True`, to the whole column. All other timestamps are `YYYY-MM-DD`.
4. **"Booked" means `booking_channel` is not `Walk_In`.** A walk-in has no booking to miss.
5. **Legacy files come from `data/processed/ingested_*.parquet`, where every column is text.** Cast timestamps with `pd.to_datetime`, and `lead_time_hours` and `preauth_delay_mins` with `pd.to_numeric`. `analyzer_downtime` is the text `'0'` or `'1'`.
6. **Durations are reported as median and 90th percentile (P90)**, never mean alone.
7. **Suppress segments with n < 30** and show the count beside every rate.
8. **Window:** 2025-11-01 to 2026-11-19. Report overall and by clinic, city, specialty and booking channel. Add branch tier, insurance plan and shift where relevant.
9. **Timestamps are assumed to be local clinic time. Unverified.** See check 4.

Expected timestamp pattern per the data dictionary, used as a validation test:

| `appointment_status` | `checkin_timestamp` | `consult_start` / `consult_end` | Used in |
| --- | --- | --- | --- |
| `Completed` | Present | Present | Wait time, utilisation |
| `Left_Without_Seen` | Present | NULL | Walkout rate |
| `No_Show` | NULL | NULL | No-show rate |

---

## 1. No-Show Rate

- **Formula:** `count(appointment_status = 'No_Show') / count(booked appointments)`, de-duplicated, all three statuses in the denominator.
- **Source:** ledger `appointment_id`, `appointment_status`, `booking_channel`, `scheduled_timestamp`.
- The overall rate including walk-ins is shown beside it.
- `Left_Without_Seen` is not a no-show. Those patients attended (metric 2).
- The ledger has no cancellation status, so `No_Show` is the working measure of the brief's "no-shows or last-minute cancellations". Compare the rate with the brief's 24% as a sanity check and report any gap.
- Shift is derived from the hour of `scheduled_timestamp`: 07:00-13:00 morning, 13:00-19:00 afternoon.

## 2. Walkout Rate

- **Formula:** `count(Left_Without_Seen) / count(rows with checkin_timestamp)`.
- **Source:** ledger `appointment_status`, `checkin_timestamp`; kiosk `LWBS_EXIT_DETECTED` events to cross-check.
- Always shown beside Wait Time, because walkouts have no `consult_start`.

## 3. Reminder Reschedule Rate

- **Formula:** `count(patient_response = 'RESCHEDULE_REQ') / count(reminders where delivery_state = 'Delivered')`.
- **Source:** `ingested_sms_reminders.parquet`: `appt_ref`, `delivery_state`, `patient_response`, `lead_time_hours`. Join to the ledger on `appt_ref = appointment_id`.
- Exclude `Failed_DND` and `Undelivered` rows. A reply to an undelivered message is a data error (some `Failed_DND` rows show `CONFIRMED`).
- `lead_time_hours` is when the reminder was sent, not when the patient replied. Do not call this metric "late cancellation".
- Check whether `appt_ref` is unique. If not, the denominator counts reminders, not appointments. State which one is reported.
- Related analysis: no-show rate by `patient_response` and by `lead_time_hours`.

## 4. Wait Time

- **Formula:** `consult_start_timestamp - checkin_timestamp`, in minutes.
- **Source:** ledger `checkin_timestamp`, `consult_start_timestamp`, `scheduled_timestamp`, `appointment_status`.
- `Completed` visits with both timestamps only. Exclude negative values and count them as data errors. Count waits over 360 minutes (longer than a shift) and review before deciding on a cap.
- Report median, P90 and share waiting more than 30 minutes (proposed threshold).
- **Adjusted Clinic Delay (secondary):** `consult_start - max(checkin, scheduled)`, booked appointments only. A patient who arrives early and is seen on time has no clinic delay.
- **Bias:** walkouts are missing, so this understates congestion. Show the Walkout Rate beside it. Where a kiosk `LWBS_EXIT_DETECTED` event has an exit time, report walkout wait (exit time minus check-in) separately.
- Breakdowns: clinic, shift, hour of day, specialty, branch tier, doctors on shift.
- Out of scope: `preauth_delay_mins` (HMO front-desk wait) and kiosk queue events. These are separate drivers.

## 5. Lab Turnaround Time

- **Formula:** `result_ready_ts - sample_collected_ts`, in minutes.
- **Source:** `ingested_lab_turnaround.parquet`: `lab_order_id`, `encounter_id`, `facility_code`, `panel_type`, `sample_collected_ts`, `result_ready_ts`, `analyzer_downtime`. Join to the ledger on `encounter_id = appointment_id`.
- Exclude null timestamps and non-positive TAT. Count and report them, along with orders whose `encounter_id` has no ledger match.
- **Headline includes all orders.** Downtime orders (`analyzer_downtime = '1'`) are reported beside it, with the share of orders affected. Patients wait for results whatever the cause.
- Report median and P90 by `panel_type` and clinic. Never pool across panel types.
- No official target exists. Flag slow orders against an internal benchmark per panel (for example 2x the panel median) and document it as a team choice.

## 6. Utilisation

- **Primary, doctor time:** `sum(consult_end - consult_start, in minutes) / (active_doctors x (360 - system_outage_mins))`, per clinic, date and shift.
- **Secondary, room time:** same numerator over `consultation_rooms x (360 - system_outage_mins)`.
- **Source:** ledger `clinic_code`, `consult_start_timestamp`, `consult_end_timestamp`, `consultation_rooms`; roster `roster_date`, `clinic_code`, `shift_window`, `active_doctors`, `system_outage_mins`. Join on upper-cased `clinic_code` + date + shift.
- `Completed` visits only. Each shift is 360 minutes. Assign a consult to the shift it starts in, so consults running past 19:00 stay in their start shift.
- Flag any shift above 100% instead of capping. Consult minutes are not total working time, so values above 100% usually mean overlapping consults or bad timestamps.
- Doctors are primary because the brief is about idle specialist hours and the numerator is time. Check the share of shifts where `active_doctors < consultation_rooms`. If rooms are the binding limit in most shifts, make room time primary.
- `active_nurses` is not used.

## 7. Capacity Lost to No-Shows

- **Formula:** `count(No_Show) x clinic median consult minutes / 60`, in specialist hours, per clinic and month.
- An estimate. It assumes a no-show slot would have lasted a median consult and could not be refilled.

---

## Checks before sign-off

| # | Check | Pass condition |
| --- | --- | --- |
| 1 | Inspect the 30,000 duplicate IDs | Exact copies, or conflict count logged |
| 2 | Cross-tab `appointment_status` by null pattern of check-in and consult timestamps | Matches the pattern table. Ledger nulls differ by 10,474 rows (337,266 check-in vs 347,740 consult), which should roughly match walkouts before de-duplication. |
| 3 | Cross-tab `Walk_In` by status | Confirms walk-ins can be excluded cleanly |
| 4 | Median of `checkin - scheduled` by city, Completed only | No whole-hour offsets by city. If present, timestamps are not all local time. |
| 5 | Distinct `patient_response` values and `appt_ref` uniqueness | Confirms no cancel code exists and fixes the reminder denominator. Both appear in `docs/legacy_csv_overview.md`. |
| 6 | Kiosk `LWBS_EXIT_DETECTED` events matched to `Left_Without_Seen` | Match share reported, and whether they carry a usable exit time |
| 7 | Lab orphan rate and non-positive TAT | Counts reported |
| 8 | Share of shifts with utilisation above 100%; share with `active_doctors < consultation_rooms` | First is low. Second decides doctor vs room as primary. |
| 9 | No-show rate vs the brief's ~24% | Close to 24%, or the gap is explained |
