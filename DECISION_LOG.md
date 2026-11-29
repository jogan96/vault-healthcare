# Engineering & Analytical Decision Log

**Team Name:** Team Journey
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

*To be completed. Metric definitions are drafted by Hawa and Stella and signed off by Sewa.*

- **Primary Business Metric:** [Define exact formula and business rationale]
- **Secondary Operational Metrics:** [Define formulas]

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
| Date | Change | By |
|---|---|---|
| 2026-11-29 | Restructured to the programme template; added governance section and DE-01 to DE-09 | @sewaesque |
