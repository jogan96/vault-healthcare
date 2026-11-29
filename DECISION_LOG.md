# Engineering & Analytical Decision Log

**Team Name:** Team Jessy

**Industry Track:** Healthcare & Life Sciences

**Project:** Outpatient Clinic Capacity, No-Shows & Turnaround Bottlenecks

> **Instructions:** Log every major data transformation and data visualization assumption, metric definition, engineering, modeling choice, and architectural trade-off here. Evaluators review this file to understand *how* your team thinks.

---

## 1. Data Cleaning & Schema Decisions

Entries DE-01 to DE-09 are recorded by Jessica (data engineering). Evidence: docs/schema_findings.md and docs/schema_overview.md.

| Date | Decision / Assumption | Alternatives Considered | Rationale & Impact | Owner |
|---|---|---|---|---|
| 2026-11-27 | **DE-01:** Keep one row per appointment_id. Keep rule to be set after checking whether duplicates are exact copies or conflicting versions. *(Pending)* | Keep all rows | Duplicates would double-count visits and distort no-show rates. 2,030,000 rows but 2,000,000 unique IDs. Risk: if duplicates conflict, the rule may discard the more accurate record. | @jogan96 |
| 2026-11-27 | **DE-02:** Convert all clinic codes to upper case. *(Decided)* | Lower case | The ledger has 24 codes for 12 clinics, and the roster already uses upper case. Casing carries no meaning. | @jogan96 |
| 2026-11-27 | **DE-03:** Parse scheduled_timestamp as day-first. Log values that fail to parse. *(Decided)* | Month-first | Values such as 31/12 show the format is day-first. Values in another format will fail to parse and are counted. | @jogan96 |
| 2026-11-27 | **DE-04:** Standardise gender to F / M; blanks become Unknown. *(Decided)* | Drop rows with blank gender | Dropping would remove about 42,000 visits. Limitation: the Unknown group (2.1%) cannot be included in gender-based fairness checks. | @jogan96 |
| 2026-11-27 | **DE-05:** Re-check conflicts after DE-04, then use each patient's most frequent value. *(Pending)* | Value from the most recent visit | Most frequent is less sensitive to a single entry error. 89 patients have conflicting birth year or gender. Risk: a repeated error would persist. | @jogan96 |
| 2026-11-27 | **DE-06:** Label missing insurance plan as Unknown and keep the rows. *(Decided)* | Drop these rows | Dropping would bias the sample. 4.0% of visits are blank. Unknown hides whether patients were uninsured or the field was not recorded. | @jogan96 |
| 2026-11-27 | **DE-07:** Treat appt_ref (SMS), encounter_id (lab), visit_id (HMO) and appointment_id (kiosk) as the ledger's appointment_id. *(Decided; match rates to be added)* | None; mapping comes from the data dictionary | Some records may not match if key formats differ; match rates will be reported. | @jogan96 |
| 2026-11-27 | **DE-08:** Convert all timestamps to UTC. *(Pending; ledger time zone still to be confirmed)* | Keep local time | Local time is fine within one clinic but wrong across clinics. Risk: daylight saving changes (e.g. Cairo, Casablanca) could shift times by an hour. | @jogan96 |
| 2026-11-27 | **DE-09:** Source public holidays for 7 countries and daily weather for 7 cities, 1 Nov 2025 to 20 Nov 2026. *(Decided; handed to Paul)* | Nigeria only | The schema check showed 7 countries. Weather is per city, not per clinic. | @jogan96 |

---

## 2. KPI & Metric Definitions

Full definitions, fields and edge cases: `docs/metric_definitions.md`. All metrics use the de-duplicated ledger. Walk-ins are excluded from booking-based metrics. Durations are reported as median and P90.

- **Primary Business Metric:** No-Show Rate = `count(No_Show) / count(non-Walk_In appointments)`. No-shows drive idle specialist hours and are the headline problem in the case study (about 24% of appointments end in no-shows or last-minute cancellations).
- **Secondary Operational Metrics:**
  - **Walkout Rate:** `count(Left_Without_Seen) / count(checked-in patients)`
  - **Reminder Reschedule Rate** (reminder-based signal, reported separately from no-show): `count(RESCHEDULE_REQ) / count(Delivered reminders)`
  - **Wait Time:** `consult_start - checkin` in minutes, Completed visits only
  - **Lab Turnaround:** `result_ready_ts - sample_collected_ts` in minutes, all orders, with downtime orders shown beside it; by panel
  - **Utilisation:** `consult minutes / (active_doctors x (360 - system_outage_mins))` per clinic, date and shift; room time as secondary
  - **Capacity Lost to No-Shows:** `count(No_Show) x clinic median consult minutes / 60`, in specialist hours

### Metric decisions

| Date | Decision / Assumption | Alternatives Considered | Rationale & Impact | Owner |
|---|---|---|---|---|
| 2026-11-29 | No-show rate excludes `Walk_In` from the denominator. | Include all appointments | A walk-in has no booking to miss, so including them dilutes the rate. The overall rate is shown beside it. | @github-handle |
| 2026-11-29 | `Left_Without_Seen` is a separate walkout rate, not part of no-show. | Merge into no-show or into "attrition" | These patients attended. The cause (waiting) differs from a missed appointment, and merging would hide it. By the ledger null counts they are only about 0.5% of rows, so they cannot explain a 24% figure. | @github-handle |
| 2026-11-29 | `No_Show` is the working measure of "unnotified no-shows or last-minute cancellations". Reschedule rate is reported separately, under its own name. | Infer cancellations from `No_Show` rows with a reminder reply; use `lead_time_hours` as notice | The ledger records one outcome for a missed booking and no separate cancellation event, and the kiosk has no cancel event type. `lead_time_hours` is send time, not reply time, so a "late" cutoff cannot be applied. | @github-handle |
| 2026-11-29 | Reminders with `Failed_DND` or `Undelivered` are excluded from response-based metrics. | Keep all rows | Some failed messages show a `CONFIRMED` reply, which is impossible. Keeping them would inflate response rates. | @github-handle |
| 2026-11-29 | Wait time and lab turnaround are reported as median and P90. | Mean only | A few extreme values distort the mean. P90 shows the experience of the worst-served patients. | @github-handle |
| 2026-11-29 | Wait time runs from check-in to consult start. Adjusted clinic delay (`consult_start - max(checkin, scheduled)`) is secondary. | Measure from scheduled time only | Early arrivals are not clinic delay. Check-in is when the patient starts waiting in the clinic. | @github-handle |
| 2026-11-29 | Lab turnaround headline includes all orders. Analyzer downtime orders are reported beside it. | Exclude downtime from the headline | Patients wait for results whatever the cause. Excluding downtime would understate their experience. The split still shows how much is equipment. | @github-handle |
| 2026-11-29 | Utilisation uses doctor time as primary capacity and room time as secondary. Shift assigned by consult start. Outage minutes subtracted from the shift. | Rooms as primary capacity | The brief is about idle specialist hours and the numerator is time. To be confirmed by checking the share of shifts where `active_doctors < consultation_rooms`. If rooms are the binding limit, switch primary. | @github-handle |
| 2026-11-29 | Add "capacity lost to no-shows" in specialist hours. | Report the rate only | A rate is hard for leadership to act on. Hours translate no-shows into idle clinician time. It is an estimate and assumes the slot could not be refilled. | @github-handle |
| 2026-11-29 | Segments with n < 30 are suppressed. Counts are shown beside every rate. | Show all segments | Small cells produce unstable rates and misleading clinic comparisons. | @github-handle |

---

## 3. Modeling, AI & Architecture Trade-Offs

*To be completed by Paul as modelling decisions are made.*

| Date | Decision | Alternatives Considered | Rationale & Trade-Off | Owner |
|---|---|---|---|---|
| | | | | |

---

## 4. Known Limitations & Next Steps

- DE-01, DE-05 and DE-08 are still pending (see Section 1).
- Unknown gender (2.1% of visits) cannot be included in gender-based fairness checks (DE-04).
- Weather is per city, not per clinic (DE-09).
- SMS records cover only about 16% of appointments, lab 7% and HMO 4%, so signals from those sources describe a minority of patients.
- Wait time and consultation length exist only for completed visits.
- **Late cancellations are not recorded separately.** The brief's "no-shows or last-minute cancellations" maps to the single `No_Show` status, so the two cannot be split. Kiosk events have no cancellation type either. The reschedule rate gives a partial view from reminder replies.
- **The 24% figure is a sanity check, not a target.** The ledger's `No_Show` rate is compared against it, and any gap is reported with the likely reason.
- **Wait time understates congestion.** Walkouts have no consultation start, so the longest waiters are missing. The walkout rate is reported beside it.
- **Timezone is unverified.** Timestamps are assumed to be local clinic time across 4 time zones. If the ledger mixes local and UTC, wait figures could be off by whole hours.
- **Utilisation is an approximation.** Consult minutes are not total doctor working time. Consults running past 19:00 are counted in their start shift, and values above 100% are flagged, not corrected. `active_nurses` is not used.
- **No official lab turnaround target exists.** Slow orders are flagged against a team-chosen benchmark per panel.
- **Duplicate handling affects every rate.** 30,000 duplicate IDs are removed, and the keep rule changes counts if duplicates conflict.

**Next steps**

1. Check timezones by comparing kiosk `tz_offset` with the ledger timestamps before reporting wait times.
2. Use kiosk `LWBS_EXIT_DETECTED` events to estimate how long walkouts waited.
3. Test whether SMS lead time and reply (`CONFIRMED` vs `NO_REPLY`) predict no-shows, and recommend reminder timing from it.
4. Compare `active_doctors` with `consultation_rooms` per shift to confirm the primary capacity unit.
5. Add external context (public holidays, weather, transport) and test its effect on no-shows.

---

## 5. AI Governance, Privacy & Fairness

Owner: Sewa (@sewaesque).

**Privacy review so far (2026-11-29):** docs/schema_overview.md, docs/schema_findings.md and the files in PRs #40 and #41 were checked for data files, patient identifiers, example rows and credentials. None were found. Code logic was not reviewed. This covers those files only; the final check before the repo goes public is on 6 December.

**Open risks to confirm.** These are risks raised for the team to answer, not decisions.

| Date | Risk | Why it matters | Question to confirm | Owner |
|---|---|---|---|---|
| 2026-11-29 | The cleaned dataset joins patient_id with age, gender, city, distance, specialty and exact timestamps | This combination can identify a person without a name | Confirm data/processed/ stays out of the repo, and who has access to it | @jogan96 |
| 2026-11-29 | Data includes children (birth_year up to 2023) | Minors need extra care | Is the data real or synthetic? Are there extra rules for minors? | @jogan96 |
| 2026-11-29 | Specialty (OB/GYN, Pediatrics, Dental) and triage acuity sit next to patient IDs | Health information is sensitive | Will the app display these at patient level? | Paul |
| 2026-11-29 | Phone numbers must exist for SMS | Contact details are direct identifiers | Where are they stored, and do they ever reach the repo? | @jogan96 |
| 2026-11-29 | SMS coverage is about 16%; Failed_DND and Undelivered may reflect phone access | Patients without SMS records could look higher risk for reasons unrelated to attendance | Will the model use SMS fields, and how are missing records treated? | Paul, @Hawa-Hardy |
| 2026-11-29 | insurance_plan and hmo_tier can stand in for income | The model could treat lower-income patients unequally | Are these model inputs? | Paul |
| 2026-11-29 | distance_km, city and gender are possible fairness inputs | Groups could be ranked unequally | Review in the 4 December fairness review | @sewaesque, Paul |
| 2026-11-29 | The risk ranking could be used to deprioritise patients | High-risk patients could get worse access | Agree that the score only triggers extra support, such as reminders or calls, never fewer slots | Whole team |
| 2026-11-29 | No-show and walkout labels may be incomplete (kiosk detected 1,537 walkouts; ledger has 10,335 Left_Without_Seen) | The model learns from imperfect labels | Note in limitations | @Hawa-Hardy, Paul |

---

## 6. Change History

| Date | Change | By |
|---|---|---|
| 2026-11-29 | Restructured to the programme template; added governance section and DE-01 to DE-09 | @sewaesque |
| 2026-11-29 | Added metric definitions, metric decisions, and known limitations/next steps | @Hawa-Hardy |