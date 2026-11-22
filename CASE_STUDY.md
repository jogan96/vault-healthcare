# Industry Case Study: Outpatient Clinic Capacity, No-Shows & Turnaround Bottlenecks

**Industry Track:** Healthcare  
**Stakeholder Audience:** Clinical Operations & Executive Leadership

---

## 1. Executive Context & Problem Statement

Across our network of outpatient diagnostic and consultation clinics, roughly 24% of scheduled patient appointments end in unnotified no-shows or last-minute cancellations. Simultaneously, peak morning windows experience severe waiting-room congestion and delayed diagnostic lab turnaround times, leading to both idle specialist hours and dissatisfied patients.

Clinical Operations leadership needs your team to diagnose the systemic drivers behind missed appointments and operational bottlenecks, and deliver a practical decision-support solution that helps clinic managers optimize scheduling, patient outreach, and resource allocation.

---

## 2. Available Data Landscape

Patient and clinic records are spread across separate administrative and diagnostic systems:
* **Core Clinical & Booking Store:** Multi-table relational database containing patient demographics, appointment bookings, and branch capacity records (`healthcare_core.db`).
* **Diagnostic Lab & Billing Exports:** Legacy departmental turnaround and billing reconciliation sheets exported from clinic branches (CSV archives).
* **Patient Outreach & Check-In Logs:** Raw SMS reminder delivery and front-desk check-in event streams (`clinic_events.jsonl`).
* **External Context:** Teams are expected to identify, source, and integrate relevant external public data (such as public holiday schedules, local weather patterns, or transit/regional accessibility indicators) to strengthen operational planning.

*Access links to the internal data stores will be shared with your Team Lead upon repository setup.*

---

## 3. Expected Deliverables

Your team owns the end-to-end framing, architecture, product naming, and technical execution. Your team must deliver:

1. **Public GitHub Repository:** Clean, reproducible codebase with a clear `README.md` and setup instructions.
2. **Engineering & Analytical Decision Log (`DECISION_LOG.md`):** Documentation of data reconciliation assumptions, metric definitions, trade-offs, and limitations.
3. **Accessible Working Solution:** A live, interactive product (such as a clinic operations dashboard, no-show triage tool, or interactive scheduling assistant) that stakeholders can use directly without running local code.
4. **Executive Walkthrough (3 to 5 Minutes):** A recorded video demonstrating the business insights uncovered, the live solution in action, and concrete recommendations for leadership.
