# Engineering & Analytical Decision Log

**Team Name:** Team Jessy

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
| 2026-12-05 | **DE-19:** The app reads only aggregate outputs from the pipeline (make_overview.py, train.py), never patient-level data. *(Decided)* | Uploading the dataset to the app; exporting charts by hand | Keeps patient data off the public app while staying connected to the pipeline. Verified on 5 Dec: re-running `make_overview.py` reproduced the committed `overview.json` exactly. The minimum group-size setting has since been raised from 20 to 30 in `make_overview.py`, with `min_cell_size` also set to 30 in `summary.json`. Paul confirmed that the dataset contains no individual appointment records and that values entered into the Streamlit Triage form are not saved or recorded. The model privacy report was reviewed, and the SHA-256 hash independently calculated for `model.joblib` matched the hash in the report. The model file was not opened or executed. Paul confirmed that the 30-record suppression rule also applies to the clinic-level kiosk statistics and lab turnaround breakdowns by test panel in `overview.json`. | @jogan96 (with Paul) |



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

*To be completed by Paul as modelling decisions are made.*

| Date | Decision | Alternatives Considered | Rationale & Trade-Off | Owner |
|---|---|---|---|---|
| 2026-12-06 | **MLE-01:** Switch the app from FastAPI/Hugging Face to Streamlit Community Cloud. The prototype app is a Streamlit app (`app/streamlit_app.py`) hosted on Streamlit Community Cloud. | Paid Hugging Face plan (cost); Render (separate repo, sleeps); local tunnel (temporary). | **Rationale:** The free Hugging Face tier does not support free Docker hosting, and Gradio offers only ZeroGPU. Streamlit Community Cloud offers free hosting from GitHub. **Trade-offs:** Model, features, training and artifacts remain unchanged; FastAPI/Docker files removed; `scikit-learn` pinned to `1.7.2`; free apps sleep when idle; repo owner must configure link sharing; model and aggregate files require privacy review (Sewa) before the repo goes public. | @Emakporpaul |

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
| 2026-12-08 | Added initial qualitative fairness review findings from live app testing, covering booking channel, distance, insurance, specialty, clinic and reminder-status observations, with recommendations for further evaluation | @sewaesque |
