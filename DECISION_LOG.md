# Engineering & Analytical Decision Log

**Team Name:** TeamJessy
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
| 2026-11-27 | **DE-08:** Convert all timestamps to UTC. *(Pending; ledger time zone still to be
