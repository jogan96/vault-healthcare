# Engineering & Analytical Decision Log

**Industry Track:** Healthcare & Life Sciences

**Project:** Outpatient Clinic Capacity, No-Shows & Turnaround Bottlenecks

> **Instructions:** Log every major data transformation and data visualization assumption, metric definition, engineering, modeling choice, and architectural trade-off here. Evaluators review this file to understand *how* your team thinks.

---

## 1. Data Cleaning & Schema Decisions

Entries DE-01 to DE-17 are recorded by Jessica (data engineering). Evidence: docs/schema_findings.md and docs/schema_overview.md, docs/legacy_csv_findings.md, docs/cleaning_report.md, docs/normalise_report.md, docs/kiosk_events_overview.md, docs/build_report.md and docs/data_dictionary.md.

| Date | Decision / Assumption | Alternatives Considered | Rationale & Impact | Owner |
|---|---|---|---|---|
| 2026-11-28 | **DE-01:** Dropped exact duplicate rows, leaving one row per appointment_id (2,000,000). A fallback rule (keep the most complete version) stays in the code for future data. *(Decided)* | Keep all rows | 2,030,000 rows but 2,000,000 unique IDs; all 30,000 extra rows were exact copies, so no information was lost. Duplicates would double-count visits and distort no-show rates. | @jogan96 |
| 2026-11-27 | **DE-02:** Convert all clinic codes to upper case. *(Decided)* | Lower case | The ledger has 24 codes for 12 clinics, and the roster already uses upper case. Casing carries no meaning. | @jogan96 |
| 2026-11-27 | **DE-03:** Parse scheduled_timestamp as day-first. Log values that fail to parse. *(Decided)* | Month-first | Values such as 31/12 show the format is day-first. Values in another format will fail to parse and are counted. | @jogan96 |
| 2026-11-27 | **DE-04:** Standardise gender to F / M; blanks become Unknown. *(Decided)* | Drop rows with blank gender | Dropping would remove about 42,000 visits. Limitation: the Unknown group (2.1%) cannot be included in gender-based fairness checks. | @jogan96 |
| 2026-11-28 | **DE-05:** Used each patient's most frequent birth year and gender for the 89 patients with conflicting details. *(Decided)* | Value from the most recent visit | 89 patients have a different birth year or gender on different visits. The count stayed at 89 after standardising gender, so these are genuine data entry differences, not label inconsistencies. Risk: a repeated error would persist. | @jogan96 |
| 2026-11-27 | **DE-06:** Label missing insurance plan as Unknown and keep the rows. *(Decided)* | Drop these rows | Dropping would bias the sample. 4.0% of visits are blank. Unknown hides whether patients were uninsured or the field was not recorded. | @jogan96 |
| 2026-11-27 | **DE-07:** Treat appt_ref (SMS), encounter_id (lab), visit_id (HMO) and appointment_id (kiosk) as the ledger's appointment_id. *(Decided; match rates to be added)* | None; mapping comes from the data dictionary | Some records may not match if key formats differ; match rates will be reported. | @jogan96 |
| 2026-11-29 | **DE-08:** Kept local clinic time as the main columns (*_local) for metrics and time-of-day analysis; added UTC columns (*_utc) only for comparing clinics at the same moment. *(Decided)* | Treat ledger times as UTC | Scheduled times run 07:00 to 18:59 in every city, matching local shifts. Kiosk tz_offset matches for 5 of 7 cities; Cairo and Casablanca differ by 1 hour during seasonal clock changes (kiosk uses fixed offsets). Durations are the same in either. | @jogan96 |
| 2026-11-27 | **DE-09:** Source public holidays for 7 countries and daily weather for 7 cities, 1 Nov 2025 to 20 Nov 2026. *(Decided; handed to Hawa)* | Nigeria only based on HMO files | The schema check showed 7 countries. Weather is per city, not per clinic. | @jogan96 |
| 2026-11-28 | **DE-10:** Detected each CSV's separator from its header line and converted column names to snake_case (LAB_ORDER_ID to lab_order_id). *(Decided)* | Hard-code the separator per file | The lab file uses ; and the other two use ,. Auto-detection survives future format changes. Risk: assumes the header uses the same separator as the data. | @jogan96 |
| 2026-11-28 | **DE-11:** Removed ledger duplicates before joining the SMS, lab, HMO and kiosk data. *(Decided)* | Join first, deduplicate after | All CSV keys match the ledger 100%, but joining first would copy records attached to the 30,000 duplicated appointments and inflate counts. | @jogan96 |
| 2026-11-29 | **DE-12:** Treated a missing SMS record as no reminder sent; SMS records are flagged with has_sms. *(Decided; confirmed by programme lead on 30 Nov check-in)* | Treat a missing record as unknown (log incomplete) | Only 16% of appointments have an SMS record. The programme lead confirmed missing means no reminder was sent, so appointments without a record count as not reminded in the no-show analysis. Future SMS records should be fully documented. | @jogan96 |
| 2026-11-28 | **DE-13:** Kept blank patient_response as its own category ("No response recorded"), separate from NO_REPLY. *(Decided)* | Merge blanks into NO_REPLY | 19,255 SMS records (6%) are blank and 16,568 of these were delivered, so blanks are not explained by delivery failure. NO_REPLY is a recorded state; blank means nothing was recorded. | @jogan96 |
| 2026-11-28 | **DE-14:** Kept visits where consultation starts before check-in, blanked wait_minutes and flagged them with is_wait_time_invalid. *(Decided)* | Delete the rows, or keep negative values | 19,817 completed visits (about 1.2%) have impossible waits. Deleting loses valid visits; negatives pull average waits down. Risk: wait analysis excludes these visits. | @jogan96 |
| 2026-11-28 | **DE-15:** Built the analysis dataset at one row per appointment (2,000,000), validating every join so the build stops if a join would duplicate rows. *(Decided)* | One row per event | Sources have different grains (appointment, shift, event). One row per appointment is simplest for analysis and the app and prevents double-counting. Risk: event order is summarised. | @jogan96 |
| 2026-11-28 | **DE-16:** Split the clean ledger into patients (239,849), clinics (12) and appointments (2,000,000); kept insurance_plan and distance_km per appointment. *(Decided)* | Keep one wide ledger, or move insurance and distance to patients | Repeated patient and clinic details can drift out of sync. Insurance and distance can change between visits. The analysis dataset re-joins the tables, so analysts still use one table. | @jogan96 |
| 2026-11-29 | **DE-17:** Parsed the kiosk events and summarised them per appointment (event flags, highest queue depth and triage acuity, event count); the ledger's appointment_status is the source of truth for walkouts. *(Decided)* | Use the kiosk walkout flag, or keep one row per event | 250,000 events on about 12.5% of appointments; no event times; 5% without metadata. All 1,537 kiosk walkouts are Left_Without_Seen in the ledger, but the ledger has 10,335, so the kiosk catches only 15%. | @jogan96 |
| 2026-12-02 | **DE-18:** Added public holidays (by country) and daily weather (by city) to the analysis dataset, joined on the local appointment date. *(Decided)* | Not adding external data at all; also adding transport data | Holidays from the Python holidays package. Dates were checked against each country's calendar; Islamic holidays (Eid, Prophet's Birthday) are estimated as they follow the lunar calendar, and can differ by a day between countries. Holiday names are kept in each country's language as provided by the package (e.g. Arabic for Egypt and Morocco, Kinyarwanda for Rwanda); dates are unaffected. Weather from Open-Meteo (CC BY 4.0), whose free tier is for non-commercial use; the build lab is a non-commercial learning programme (confirmed with the programme lead), and the terms must be rechecked if the product becomes commercial. Weather covers all 7 cities for every day with no gaps and matches each city's climate, but model-based data tends to over-count light-rain days, so "rainy day" is approximate. Effects may differ by country: holiday counts vary (11–20 per country), Eid mainly applies in Egypt, Morocco, Nigeria and Kenya, and weather depends on each city's climate, with one city per country. Transport not sourced: no consistent free source for all 7 cities, and distance to clinic is already a proxy for access. Initial EDA found no holiday or rain effect on no-shows (21.1% on holidays vs 21.2% otherwise), so holidays are not used in the model. | @jogan96 |
| 2026-12-05 | **DE-19:** The app reads only aggregate outputs from the pipeline (make_overview.py, train.py), never patient-level data. *(Decided)* | Uploading the dataset to the app; exporting charts by hand | Keeps patient data off the public app while staying connected to the pipeline. Verified on 5 Dec: re-running `make_overview.py` reproduced the committed `overview.json` exactly. The minimum group-size setting has since been raised from 20 to 30 in `make_overview.py`, with `min_cell_size` also set to 30 in `summary.json`. Paul confirmed that the dataset contains no individual appointment records and that values entered into the Streamlit Triage form are not saved or recorded. The model privacy report was reviewed, and the SHA-256 hash independently calculated for `model.joblib` matched the hash in the report. The model file was not opened or executed. Paul confirmed that the 30-record suppression rule also applies to the clinic-level kiosk statistics and lab turnaround breakdowns by test panel in `overview.json`. Live app deployed on 7 Dec on Streamlit Community Cloud.| @jogan96 (with Paul) |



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
| 2026-11-29 | No-show rate excludes `Walk_In` from the denominator. | Include all appointments | A walk-in has no booking to miss, so including them dilutes the rate. The overall rate is shown beside it. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | `Left_Without_Seen` is a separate walkout rate, not part of no-show. | Merge into no-show or into "attrition" | These patients attended. The cause (waiting) differs from a missed appointment, and merging would hide it. By the ledger null counts they are only about 0.5% of rows, so they cannot explain a 24% figure. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | `No_Show` is the working measure of "unnotified no-shows or last-minute cancellations". Reschedule rate is reported separately, under its own name. | Infer cancellations from `No_Show` rows with a reminder reply; use `lead_time_hours` as notice | The ledger records one outcome for a missed booking and no separate cancellation event, and the kiosk has no cancel event type. `lead_time_hours` is send time, not reply time, so a "late" cutoff cannot be applied. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | Reminders with `Failed_DND` or `Undelivered` are excluded from response-based metrics. | Keep all rows | Some failed messages show a `CONFIRMED` reply, which is impossible. Keeping them would inflate response rates. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | Wait time and lab turnaround are reported as median and P90. | Mean only | A few extreme values distort the mean. P90 shows the experience of the worst-served patients. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | Wait time runs from check-in to consult start. Adjusted clinic delay (`consult_start - max(checkin, scheduled)`) is secondary. | Measure from scheduled time only | Early arrivals are not clinic delay. Check-in is when the patient starts waiting in the clinic. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | Lab turnaround headline includes all orders. Analyzer downtime orders are reported beside it. | Exclude downtime from the headline | Patients wait for results whatever the cause. Excluding downtime would understate their experience. The split still shows how much is equipment. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | Utilisation uses doctor time as primary capacity and room time as secondary. Shift assigned by consult start. Outage minutes subtracted from the shift. | Rooms as primary capacity | The brief is about idle specialist hours and the numerator is time. To be confirmed by checking the share of shifts where `active_doctors < consultation_rooms`. If rooms are the binding limit, switch primary. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | Add "capacity lost to no-shows" in specialist hours. | Report the rate only | A rate is hard for leadership to act on. Hours translate no-shows into idle clinician time. It is an estimate and assumes the slot could not be refilled. | @Hawa-Hardy, @Pee-Lagho |
| 2026-11-29 | Segments with n < 30 are suppressed. Counts are shown beside every rate. | Show all segments | Small cells produce unstable rates and misleading clinic comparisons. | @Hawa-Hardy, @Pee-Lagho |

---

## 3. Modeling, AI & Architecture Trade-Offs

Modelling and app decisions, recorded by Paul (MLE-01 to MLE-22).

| Date | Decision | Alternatives Considered | Rationale & Trade-Off | Owner |
|---|---|---|---|---|
| 2026-12-06 | **MLE-01:** Switch the app from FastAPI/Hugging Face to Streamlit Community Cloud. The prototype app is a Streamlit app (`app/streamlit_app.py`) hosted on Streamlit Community Cloud. | Paid Hugging Face plan (cost); Render (separate repo, sleeps); local tunnel (temporary). | **Rationale:** The free Hugging Face tier does not support free Docker hosting, and Gradio offers only ZeroGPU. Streamlit Community Cloud offers free hosting from GitHub. **Trade-offs:** Model, features, training and artifacts remain unchanged; FastAPI/Docker files removed; `scikit-learn` pinned to `1.7.2`; free apps sleep when idle; repo owner must configure link sharing; model and aggregate files require privacy review (Sewa) before the repo goes public. | @Emakporpaul |

### A. Scope and definitions

#### MLE-02 Product scope: a no-show risk triage tool
- *Decision:* The prototype scores an appointment's no-show risk, assigns a tier (Low, Medium, High), suggests a staff action and shows the factors behind the score ("what raises this risk"). It does not book or change appointments.
- *Why:* The team plan is about triage and prioritising follow-up. Explaining each score and pairing it with an action makes the AI output usable by staff.
- *Alternatives:* AI chatbot (staff ask "which appointments tomorrow are high risk?"), full scheduling system. Both left as later add-ons.
- *Status:* Decided.

#### MLE-03 Product name: HOPES Triage
- *Decision:* The product is called HOPES Triage, short for Healthcare Outpatient Prediction & Evaluation Support.
- *Why:* The team chose a name built from the team's surname initials (H, O, P, E, S).
- *Status:* Agreed by the team.

#### MLE-04 Population and target definition
- *Decision:* Model the 1,519,953 booked appointments (walk-ins excluded). Target: No_Show = 1; Completed and Left_Without_Seen = 0. Baseline no-show rate 21.23%.
- *Why:* A walk-in has no booking, so it cannot be a no-show. The definition matches Hawa's EDA (PR #56). Leadership's ~24% figure is probably explained by cancellations that never reach the ledger, since it has no Cancelled status.
- *Alternatives:* Use all 2,000,000 rows (would give roughly 16% and dilute the target); drop Left_Without_Seen rows.
- *Impact:* "No-show" in the app means the ledger's No_Show only. Stated as a limitation.
- *Status:* Decided; aligned with Hawa's EDA.

#### MLE-05 Score the day before the visit, using only booking-time information
- *Decision:* Every model input must be known the day before the appointment. Columns that exist only after the patient arrives (check-in, consultation, wait time, kiosk events, lab orders, HMO claims, EHR outage minutes) are excluded.
- *Why:* For no-shows those columns are blank, so using them would leak the answer and make offline scores meaningless.
- *Alternatives:* Score on the morning of the visit (more reminder data, less time to act).
- *Status:* Decided.

#### MLE-06 Booking lead time not used
- *Decision:* No booking lead time feature.
- *Why:* The ledger has no booking date (confirmed). sms_lead_time_hours is when a reminder was sent, not when the visit was booked.
- *Follow-up:* Add the feature if clinics start recording booking dates (see Future improvements in the README).
- *Status:* Decided.

### B. Features

#### MLE-07 Features used
- *Decision:* Specialty, booking channel, clinic, city, branch tier, insurance plan, distance, weekday, hour, shift, consultation rooms, and optional patient history (earlier visits, earlier no-show rate, computed from earlier visits only).
- *Why:* Known at booking time and defensible. History is computed only from earlier appointments, so it cannot leak the label. In this data it adds almost nothing, so it stays optional in the form.
- *Status:* Decided.

#### MLE-08 Age, gender and roster staffing excluded
- *Decision:* Gender, age and roster staffing are not model inputs. Gender and age are kept only for the fairness check.
- *Why:* No-show rates are flat across age and gender (about 21%), and dropping them left accuracy unchanged (ROC-AUC 0.594). Leaving them out also keeps the public form free of personal attributes.
- *Status:* Decided. Matches Hawa's EDA.

#### MLE-09 Public holidays and weather excluded
- *Decision:* is_public_holiday, rain and temperature are not model inputs, and there is no holiday field in the form.
- *Why:* No effect found: 21.1% no-shows on holidays against 21.2% on other days; rain and temperature bands were flat (21.1% to 21.3%). Adding the holiday flag also made predictions unstable: one identical test appointment moved from 41% to 67%. Weather in the data is the actual weather, which the app could not know the day before.
- *Alternatives:* Keep the flag (adds noise); use forecast weather (not in the dataset).
- *Status:* Decided; Hawa's EDA agrees; team lead informed (see DE-18).

#### MLE-10 SMS fields stay out of the risk score; used for suggested actions
- *Decision:* The score ignores SMS fields. Reminder status drives the suggested action and a documentation note. Status labels shown to staff: "Not sent", "Failed to deliver", "Delivered, patient confirmed", and so on. Wording matches DE-12.
- *Why:* Only about 16% of appointments (21% of booked) have an SMS log, and a blank means "no log entry", not proof that nothing was sent. Records are linked to fewer no-shows (17% against 22.3%), but delivery and reply made no difference, which points to selection, not a reminder effect. Reminders sent 72 hours ahead show higher no-shows (25.3%) than those sent 2 to 48 hours ahead (about 16%). Adding SMS features moved ROC-AUC only from 0.594 to 0.604.
- *Impact:* No causal claim that reminders reduce no-shows. "Not sent" is an operational status for staff, not a statistic about reminders.
- *Status:* Decided; wording confirmed by the team lead.

#### MLE-11 Keep the full feature set for the demo
- *Decision:* Keep the wider feature set, although three features give the same accuracy.
- *Why:* A model with only channel, insurance and distance scored ROC-AUC 0.594, identical to the full model, and an explicit 15 km flag added nothing because the trees already find the step. Clinic names with the city were requested for the form.
- *Follow-up:* Consider dropping city, branch tier, specialty and rooms in a later version.
- *Status:* Decided.

### C. Model

#### MLE-12 Modelling method
- *Decision:* Time-based split (train 911,980, validation 304,007, test 303,966 appointments). Logistic regression baseline, gradient boosting (scikit-learn HistGradientBoostingClassifier), isotonic calibration on the validation set. High tier = top 10% of risk scores, Medium = next 20%, cut-offs taken from validation.
- *Why:* A time split tests on the future, as in real use. The gradient boosting model handles blanks and categories with few dependencies. Calibration makes "24%" mean about 24 in 100. Tiers follow what staff can act on.
- *Alternatives:* LightGBM (extra dependency, same role); random split (leaks patients' futures); tuning (no gain, since three features already reach the ceiling).
- *Status:* Decided.

#### MLE-13 Evaluation and the claim we make
- *Decision:* Judge the model by ranking quality in the top tiers, not accuracy. Test results: ROC-AUC 0.594, PR-AUC 0.281 against a 0.213 base rate; the top 10% of risk captures about 16% of no-shows (about 1.6 times better than random).
- *Why:* With a 21% event, accuracy would look fine for a useless model.
- *Impact:* We describe the tool as helping decide who to call first, not as predicting individual no-shows. The 12 clinics have near-identical no-show rates (21 to 22%), which is unusual for real clinics, so results are presented as findings on the case-study dataset.
- *Status:* Decided.

#### MLE-14 Fairness and proxy check
- *Decision:* Check accuracy and calibration by gender, insurance plan, branch tier and age band. Flag insurance plan and distance as possible proxies for income or location.
- *Why:* The model could point extra attention at self-pay or distant patients. Accuracy is similar across groups (ROC-AUC 0.57 to 0.60) and average predicted risk is close to the observed rate in each.
- *Impact:* Suggested actions offer help (reminders, calls, rebooking) and never penalise a patient.
- *Status:* Decided; part of Sewa's fairness review.

#### MLE-15 Suggested action rules
- *Decision:* High risk and no reminder sent: phone now. Failed to deliver: phone. Patient asked to reschedule: offer a new slot, whatever the tier. Medium: reminder or second reminder. Low: standard reminder.
- *Why:* A score without an action is hard to use, and failed or missing reminders change what staff should do.
- *Status:* Decided for the prototype; would need confirming with clinic operations before real use.

### D. Privacy

#### MLE-16 Privacy by design; minimum group size 30
- *Decision:* No patient lookup, nothing stored, no patient-level rows. The app loads only the trained model and aggregate files. Any group under 30 appointments is hidden (DE-19, raised from 20).
- *Why:* The repo goes public on 8 Dec and the team rule is n < 30. All artifact files are scanned for identifier fields (none found), and the smallest reported group has 6,344 appointments.
- *Status:* Agreed (DE-19).

#### MLE-17 Model privacy summary for Sewa's review
- *Decision:* src/model_card.py produces docs/model_privacy_summary.md listing what model.joblib contains, with automated checks and the file's SHA-256. The reviewer reads this report and does not open the joblib file.
- *Why:* A joblib file cannot be read directly, and opening one can run code. Checks pass: the largest stored array has 254 values against 911,980 training rows, and nothing resembling a training table is stored. A model derived from patient data keeps a low but non-zero re-identification risk.
- *Impact:* Rerun after any retrain.
- *Status:* Approved by Sewa (7 Dec).

### E. Overview tab and app

#### MLE-18 Overview content and definitions
- *Decision:* The Overview uses Stella's and Hawa's definitions and is generated by src/make_overview.py into app/artifacts/overview.json: typical and slowest-10% wait (invalid waits excluded, DE-14), walkout rate, waits and walkouts by branch tier and shift, hourly wait line, lab result time (normal vs analyzer downtime), kiosk queue-breach rate, no-show rate by distance, channel, insurance and weekday.
- *Why:* The numbers must match the team's analysis (21.2% no-shows, typical wait 65 min, slowest 10% 111 min, lab 43 and 113 min, downtime 112 against 37 min). Lab orders with a result before the sample are excluded (none found); lab times are in minutes; walkout rate keeps Stella's denominator (all appointments, so 0.5%).
- *Presentation:* Plain-English labels ("typical", "9 in 10 patients wait less than this"), one computed takeaway per section, bars at least 15% above their chart's average highlighted, 7 cards in rows of 4 and 3, the distance chart included.
- *Status:* Agreed with the team lead.

#### MLE-19 Layout: two tabs, Overview first
- *Decision:* Tab 1 is the Overview (problem sections on top, model summary below); tab 2 is Triage.
- *Why:* Show the problem first, then the action.
- *Status:* Agreed.

#### MLE-20 Reproducibility and hosting safeguards
- *Decision:* Pin scikit-learn==1.7.2 (and streamlit and plotly) so model.joblib loads on the host. The app re-reads artifact files whenever they change.
- *Why:* Pickled models can fail across scikit-learn versions. A stale cache once left an old overview.json on screen after a fix.
- *Status:* Agreed by the team lead.

### F. Process

#### MLE-21 Git workflow
- *Decision:* All work on a branch with a pull request, teammates as reviewers, Hawa merging, Sewa checking privacy before the repo goes public. Data, trained models and local test folders are never committed without review.
- *Why:* The team's house rule after earlier commits went straight to main (PR #53).
- *Status:* Agreed.

#### MLE-22 Deferred
- *Cancellations:* the ledger has no Cancelled status; recommended by Hawa.
- *Booking lead time:* needs a booking date (MLE-06).
- *SMS in the score:* revisit if reminder timing and coverage improve (MLE-10).
- *Trim the feature set* in a later version (MLE-11).
- *Status:* Open for future work.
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



---

## 5. AI Governance, Privacy & Fairness

Owner: Sewa (@sewaesque).

**Privacy review so far (2026-11-29):** docs/schema_overview.md, docs/schema_findings.md and the files in PRs #40 and #41 were checked for data files, patient identifiers, example rows and credentials. None were found. Code logic was not reviewed. This covers those files only; the final check before the repo goes public is on 6 December.

**Privacy review update (2026-11-30):** The files in PRs #46 (.gitignore rules for data file types), #47 (docs/data_dictionary.md, src/make_data_dictionary.py, src/config.py) and #48 (DECISION_LOG.md, DE-01 to DE-17) were also checked for data files, patient identifiers, example rows and credentials. None were found. #47 and #48 were reviewed after they were merged. Code logic was not reviewed. 

**Privacy review update (2026-12-05):** The files in PRs #50 (README step-by-step PR instructions), #51 (DE-12 update and change history rows), #53 (ML feature engineering and model training, reviewed after merge), #54 (initial operations EDA notebook), #55 (public holidays and weather, DE-18), #56 (no-show EDA notebook, report and decision log), #57 (operations and lab turnaround rerun notebook) and #58 (DE-18 follow-ups) were checked for data files, patient identifiers, example rows and credentials. None were found. Notes: the #54 notebook loaded data from a local file path, and the #56 PDF export showed a local path in its page footer and was removed after review. An earlier notebook PR, #49, was not approved because it held a saved preview of dataset rows; it has since been removed by GitHub Support (PR link returns 404, checked by @sewaesque; commit links return 404, checked by @jogan96). The contents of app/artifacts/model.joblib were not checked directly: Jessica reports from train.py that it holds only the trained model, the probability calibration and the risk thresholds, with no data rows, and a listing of its contents has been requested. The commit history and the deployed app were not yet checked.

**Privacy review update (2026-12-07):** PR #61 (Streamlit migration) reviewed for privacy and responsible-use considerations. The regenerated `app/artifacts/summary.json` and `app/artifacts/overview.json` were checked for patient-level records and direct identifiers; none were identified in the reviewed aggregate outputs. Confirmed that `MIN_CELL` is set to 30 in `src/make_overview.py` and `min_cell_size` is set to 30 in `summary.json`. The displayed group counts in `summary.json` were above 30. Reviewed `docs/model_privacy_summary.md` and independently calculated the SHA-256 hash of `app/artifacts/model.joblib`, which matched the hash in the report. The model file was not opened or executed. Paul confirmed that the dataset contains no individual appointment records, Streamlit does not save or record user inputs, the app provides recommendations only, with staff retaining decision-making responsibility, and the 30-record suppression rule applies to the clinic-level kiosk statistics and lab turnaround breakdowns by test panel in `overview.json`. The repository has not yet been made public; final pre-publication checks remain outstanding.

**Notebook rule (2026-12-05):** Notebooks must not save raw rows or previews of the data (such as df.head() outputs) in their saved outputs.


### Fairness Review: Initial Qualitative App Testing (2026-12-08)

An initial qualitative review of the live Streamlit triage app was conducted using representative inputs and controlled comparisons. The purpose was to observe how changes to selected input variables affected estimated no-show risk and suggested actions. These tests are illustrative and do not constitute a formal statistical fairness audit.

**1. Booking channel**

Booking channel produced noticeable differences in several controlled comparisons:

- In an Accra Cardiology & Internal scenario, changing the booking channel from Call Center to Mobile App reduced estimated risk from 23% (Medium) to 16% (Low).
- In a Diagnostics & Lab scenario, changing from Call Center to Mobile App also reduced estimated risk from 23% (Medium) to 16% (Low).
- In another comparison, changing from Call Center to WhatsApp Bot reduced estimated risk from 23% to 16%.

The model identified Call Center as a positive risk contributor in some results. This raises a fairness consideration: booking channel may reflect differences in access to digital services, rather than a patient's willingness or ability to attend an appointment.

**2. Distance**

In a controlled comparison, reducing the entered distance from 500 km to 10 km reduced estimated risk by 16 percentage points, from 39% to 23%.

Distance was also identified as a risk contributor in the model's explanations. Greater distance may reflect transport and access barriers. The model team should assess whether predictions and suggested interventions differ across distance groups, and whether the model is being used appropriately for clinics and patients outside its represented conditions.

**3. Insurance**

Changing insurance from Self Pay Cash to HMO Corporate in one controlled scenario reduced estimated risk from 42% to 39%, with both results remaining High risk.

HMO Retail, National Health Scheme and Unknown were also tested in an Accra scenario. These produced 16% Low-risk results in the tested Mobile App configuration. These observations are limited to the scenarios tested and do not establish how insurance affects predictions across the full dataset.

Insurance-related predictions warrant further review because insurance category may be associated with differences in financial circumstances and access to care.

**4. Specialty and clinic**

The six available specialty categories were tested: Cardiology & Internal, Dental & Optical, Diagnostics & Lab, General Out-Patient, OB/GYN and Pediatrics.

No consistent risk difference attributable to specialty was established from the limited comparisons. Several clinic locations, including Accra, Cairo, Johannesburg, Kigali, Lagos and Nairobi, were also tested. Some tested configurations returned the same 16% Low-risk result. This does not establish that clinic or specialty has no effect across all cases.

**5. Reminder status and suggested actions**

All seven available reminder statuses were tested. In the low-risk scenarios, the estimated probability often remained at 16%, although suggested actions varied depending on the reminder status.

Examples included:
- Not sent: recommend sending a standard reminder and recording it.
- Failed to deliver: No extra action.
- Delivered, no reply: No extra action.
- Delivered, response not recorded: No extra action.
- Delivered, patient asked to reschedule: recommend offering a new slot and releasing the existing one.

In another high-risk scenario involving a reminder that failed because of Do Not Disturb settings, the app suggested a phone call. This raises a governance question: an unsuccessful SMS or Do Not Disturb status should not automatically be interpreted as consent to contact a patient through another channel. Alternative contact should respect patient preferences and consent.

**6. Human oversight and limitations**

The app describes itself as a decision-support tool and states that it does not save what users enter. The developer also confirmed that recommendations do not automatically trigger actions and that staff retain responsibility for decisions.

The model's performance is described in the app as modestly better than chance. Its estimated probabilities should therefore not be treated as reliable predictions or used as the sole basis for decisions about patient care. A low-risk result should not prevent appropriate follow-up or access to care.

**7. Further review recommended**

The model team should conduct quantitative evaluation of model performance, calibration and false-positive/false-negative rates across relevant groups, including:
- Distance bands
- Insurance categories
- Booking channels
- Clinics and locations
- Specialties

The team should also review whether suggested interventions create unequal treatment or disadvantage patients who face transport, financial or digital-access barriers.

These manual tests are preliminary observations only. They do not establish that the model is discriminatory or that it is fair across the groups represented.


**Open risks to confirm.** These are risks raised for the team to answer, not decisions.

| Date | Risk | Why it matters | Question to confirm | Owner |
|---|---|---|---|---|
| 2026-11-29 | The cleaned dataset joins patient_id with age, gender, city, distance, specialty and exact timestamps | This combination can identify a person without a name | Confirm data/processed/ stays out of the repo, and who has access to it? **Update 2026-12-05:** the Drive folder is restricted to 5 members. | @jogan96 |
| 2026-11-29 | Data includes children (birth_year up to 2023) | Minors need extra care | Is the data real or synthetic? Are there extra rules for minors? **Update 2026-12-05:** treated as real until the programme confirms. | @jogan96 |
| 2026-11-29 | Specialty (OB/GYN, Pediatrics, Dental) and triage acuity sit next to patient IDs | Health information is sensitive | Will the app display these at patient level? | Paul |
| 2026-11-29 | Phone numbers must exist for SMS | Contact details are direct identifiers | Where are they stored, and do they ever reach the repo? **Update 2026-12-05:** no phone numbers or contact details exist in the data provided (SMS log columns checked). | @jogan96 |
| 2026-11-29 | SMS coverage is about 16%; Failed_DND and Undelivered may reflect phone access | Patients without SMS records could look higher risk for reasons unrelated to attendance | Will the model use SMS fields, and how are missing records treated? | Paul, @Hawa-Hardy |
| 2026-11-29 | insurance_plan and hmo_tier can stand in for income | The model could treat lower-income patients unequally | Are these model inputs? | Paul |
| 2026-11-29 | distance_km, city and gender are possible fairness inputs | Groups could be ranked unequally | Review in the 4 December fairness review. **Update:** review pending the redesigned tool. | @sewaesque, Paul |
| 2026-11-29 | The risk ranking could be used to deprioritise patients | High-risk patients could get worse access | Agree that the score only triggers extra support, such as reminders or calls, never fewer slots | Whole team |
| 2026-11-29 | No-show and walkout labels may be incomplete (kiosk detected 1,537 walkouts; ledger has 10,335 Left_Without_Seen) | The model learns from imperfect labels | Note in limitations | @Hawa-Hardy, Paul |

---

## 6. Change History

| Date | Change | By |
|---|---|---|
| 2026-11-29 | Restructured to the programme template; added governance section and DE-01 to DE-09 | @sewaesque |
| 2026-11-29 | Added metric definitions, metric decisions, and known limitations/next steps | @Hawa-Hardy |
| 2026-11-29 | Replaced DE-01, DE-05 and DE-08; added DE-10 to DE-17 (data engineering decisions) | @jogan96 |
| 2026-11-30 | Updated DE-12 from Pending to Accepted after confirmation from the programme lead | @jogan96 |
| 2026-11-30 | Added privacy review update for PRs #46, #47 and #48 to section 5 | @sewaesque |
| 2026-12-01 | Added DE-18 (external data: holidays and weather) | @jogan96 |
| 2026-12-03 | Updated DE-18 after privacy review (sources, licence, Eid dates, holiday name languages, country differences, data checks, EDA result); DE-12 and DE-18 status set to Decided | @jogan96 |
| 2026-12-03 | Assigned metric decision owners (@Hawa-Hardy, @Pee-Lagho) and added plain-language no-show EDA summary & caveats | @Hawa-Hardy |
| 2026-12-05 | Added privacy review update for PRs #50, #51 and #53 to #58, the #49 removal, the notebook rule and access notes to section 5 | @sewaesque |
| 2026-12-07 | Updated the decision log with MLE-01 and DE-19 updates, and added the PR #61 governance review findings, including aggregate JSON checks, model privacy report review, SHA-256 comparison, developer confirmations and suppression-rule confirmation | @sewaesque |
| 2026-12-07 | README: live app link, model_card.py in pipeline, Python 3.10 to 3.12, lab finding updated, daily risk list added | @jogan96 |
| 2026-12-08 | Added Paul's modelling decisions to Section 3 as MLE-02 to MLE-22 (his hosting entry merged into MLE-01) | @jogan96 (for Paul) |
| 2026-12-08 | Added initial qualitative fairness review findings from live app testing, covering booking channel, distance, insurance, specialty, clinic and reminder-status observations, with recommendations for further evaluation | @sewaesque |
