# No-Show Exploratory Data Analysis (EDA): Key Findings

**Date:** December 3, 2026  
**Source File:** `notebooks\eda_noshows.ipynb`  
**Audience:** Clinical Operations & Executive Leadership  

---

## Findings
Findings are placed in the noshow_eda_report.md file found in the docs folder

### Quick Summary
Baseline no-show rate: 21.23% across booked appointments. This is 2.77 percentage points below leadership's ~24% reference figure.

Reason for this:
Out of the initial 2,030,000 rows, 30,000 duplicates were removed. Leaving 2,000,000 rows to e worked on. Walk-ins and walk-outs were excluded from the 2,000,000 rows. Leaving 1,519,953 rows to be worked on for the no show rate. There is also no separate `cancelled` status. It is combined with `No_Shows`
**Why a `Cancelled` status matters & why unrecorded cancellations affect the gap:** There is no `Cancelled` status in the encounter ledger (`appointment_status` only records `Completed`, `No_Show`, and `Left_Without_Seen`). If a patient calls the front desk at 8:00 AM to cancel a 9:00 AM appointment, staff may simply delete the booking from the calendar or mark it as "done" in a separate paper log. Meaning that record disappears from the dataset entirely. Along with removing 30,000 duplicate rows during cleaning and keeping walk-ins/walkouts separate, unrecorded last-minute cancellations help explain why the observed booked no-show rate (**21.23%**) sits below leadership's ~24% reference figure. We document this gap plainly rather than forcing the numbers to match 24%.

Biggest drivers of no-shows:
* **Distance above 15 km:** No-shows jump sharply from ~19.2% (within 15 km) to ~31.3%–31.6% at 15+ km.

* **Booking channel:** Call_Center (26.22%) has noticeably higher no-shows than Mobile_App (19.18%) and * WhatsApp_Bot (19.22%), and this effect stacks with longer distance.

* **Self-pay (Self_Pay_Cash):** Patients who have to pay by their themselves showed a higher 24.92% jump in no-shows than insurance/scheme options (~19.9%–20.1%).

* **Flat / minor factors with minimal effects:** Age, shift, day of week, hour, month, city/clinic tier, holidays, and rain show only small differences in this first pass.

* **SMS caveat:** Only ~21.05% of booked rows (320,000 / 16.0% of all 2,000,000 rows) have an SMS log, and 72.0-hour reminder lead times sit higher (25.35%) than 2–48 hours (~16.0%–16.4%), while booking lead time and cancellations aren't captured in the data.

---

## Big Picture Explanation

### 1. The Big Picture: Baseline No-Show Rate & the ~24% Gap
Across the full dataset (2,000,000 unique appointments from 2025-11-01 to 2026-11-19), the notebook properly focuses on booked appointments (1,519,953 rows) by excluding `Walk_In` appointments (480,047 rows, of which 9,631 had `No_Show` recorded in the ledger) and keeping `Left_Without_Seen` (10,335 total walkouts; 7,399 among booked appointments) separate rather than calling walkouts "no-shows."

* **Baseline no-show rate (booked appointments):** 21.23% (95% CI: 21.16%–21.29%, 322,633 no-shows out of 1,519,953 booked appointments).
* **Sensitivity check excluding walkouts:** 21.33% (322,633 out of 1,512,554).
* **All rows including `Walk_In`:** 16.61% (332,264 out of 2,000,000).
* **Gap to leadership's ~24% figure:** 2.77 percentage points below ~24% on booked appointments. As the notebook notes, there is no separate `Cancelled` status in the ledger (so last-minute cancellations aren't explicitly broken out) and there were duplicate records in the raw ledger—so this gap should be documented plainly rather than forced to hit 24%.

### 2. What Actually Moves No-Show Rates (Even After Controlling for Other Factors)
When the notebook runs a multivariate logistic regression on 500,000 booked appointments (controlling for channel, distance, age, specialty, insurance, gender, shift, weekday, city, public holidays, and rainfall), three clear drivers stand out:

**Travel distance (`distance_km`) — sharp jump right around 15 km:**
* Appointments within 0–5 km (19.16%) and >5–15 km (19.15%) sit right around 19.2%.
* Once you cross 15 km, the rate jumps sharply to 31.31% for >15–30 km and 31.59% for >30 km—roughly an 11–12 percentage point jump in raw rates.
* Fine-grained bins confirm the step happens right at 15 km (19.10% in the 12.5–15 km bin vs. 31.09% in the 15–17.5 km bin), staying relatively flat on either side.
* In the multivariate model, odds ratios are roughly 1.91× (>15–30 km) and 1.97× (>30 km) relative to the reference level (0–5 km), while >5–15 km is near parity.

**Booking channel (`booking_channel`) — `Call_Center` is higher across every distance:**
* Overall, `Call_Center` bookings have a 26.22% no-show rate (115,220 / 439,492), noticeably higher than `WhatsApp_Bot` at 19.22% (99,791 / 519,294) and `Mobile_App` at 19.18% (107,622 / 561,167).
* Cross-tabulating distance and channel shows the two effects stack: within 0–5 km, `Call_Center` is 24.07% vs. 17.15% (`Mobile_App`) and 17.19% (`WhatsApp_Bot`); within >15–30 km, `Call_Center` reaches 36.24% vs. 29.29% (`Mobile_App`) and 29.32% (`WhatsApp_Bot`).
* In the regression model, `Mobile_App` and `WhatsApp_Bot` have substantially lower odds of no-show than the reference channel (`Call_Center`).

**Insurance / payment type (`insurance_plan`) — self-pay is higher:**
* `Self_Pay_Cash` has a 24.92% no-show rate (97,918 / 392,917), higher than `Unknown` (20.09%), `National_Health_Scheme` (20.04%), `HMO_Corporate` (19.91%), and `HMO_Retail` (19.91%).
* In the model, `Self_Pay_Cash` carries an odds ratio of 1.342 relative to the reference category.

### 3. What Looks Flat or Minor in the First Pass
Many intuitive factors barely budge in raw breakdowns or regressions:

* **Age:** Under 18 (21.24%), 18–35 (21.25%), 36–55 (21.26%), and 56+ (21.17%) are virtually identical.
* **Shift, day of week, hour, and month:** Morning (21.21%) vs. Afternoon (21.27%), weekdays (~21.13%–21.33%), hours (~20.98%–21.45%), and full months (~20.82%–21.77%, noting Nov 2025 and Nov 2026 are partial/low-volume windows) are all very steady.
* **Geography & clinic tier:** Across all 7 cities (Johannesburg 21.42%, Lagos 21.22%, Nairobi 21.20%, Accra 21.15%, Kigali 21.14%, Cairo 21.14%, Casablanca 21.13%), the 3 branch tiers (~21.16%–21.29%), and individual clinics (~21.13%–21.46%), rates cluster tightly around the baseline.
* **Holidays and rain:** Weather joins are verified as genuinely city-specific (0.0% of dates have identical rain across all cities, with Cairo averaging 0.089 mm vs. Lagos at 5.980 mm), yet no-show rates barely differ by public holiday (21.08% vs. 21.23%), rainy day (21.16% vs. 21.29%), or rain bucket (20.99%–21.30%).

### 4. SMS Reminders: Important Nuances Before Drawing Conclusions
* **Partial coverage (`has_sms`):** Only 320,000 of 1,519,953 booked appointments (21.05% of booked appointments, or 16.0% of all 2,000,000 rows) have an SMS log entry. Coverage is consistent across distance buckets (~21.0%–21.2% have SMS logs), while "No SMS record" (1,199,953 rows) has a 22.31% no-show rate vs. 17