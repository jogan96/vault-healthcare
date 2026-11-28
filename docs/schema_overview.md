# healthcare_core.db: schema overview

Tables: clinic_capacity_roster, raw_encounter_ledger

## clinic_capacity_roster

Rows: 9,240

| Column | SQLite type | Nulls | Null % | Distinct | Values or range |
| --- | --- | --- | --- | --- | --- |
| roster_date | TEXT | 0 | 0.0% | 385 | min 2025-11-01 / max 2026-11-20 |
| clinic_code | TEXT | 0 | 0.0% | 12 | CLN-ACC-01, CLN-ACC-02, CLN-CAI-01, CLN-CMN-01, CLN-JNB-01, CLN-JNB-02, CLN-KGL-01, CLN-LAG-01, CLN-LAG-02, CLN-LAG-03, CLN-NBO-01, CLN-NBO-02 |
| shift_window | TEXT | 0 | 0.0% | 2 | Afternoon_13_19, Morning_07_13 |
| active_doctors | INTEGER | 0 | 0.0% | 16 | min 1 / max 16 |
| active_nurses | INTEGER | 0 | 0.0% | 18 | min 2 / max 19 |
| system_outage_mins | INTEGER | 0 | 0.0% | 4 | 0, 15, 30, 60 |

## raw_encounter_ledger

Rows: 2,030,000

| Column | SQLite type | Nulls | Null % | Distinct | Values or range |
| --- | --- | --- | --- | --- | --- |
| appointment_id | TEXT | 0 | 0.0% | 2,000,000 | (identifier, not shown) |
| scheduled_timestamp | TEXT | 0 | 0.0% | 35,744 | min 01/01/2026 07:00 / max 31/12/2025 18:45 |
| checkin_timestamp | TEXT | 337,266 | 16.6% | 1,549,274 | min 2025-11-01 06:51:49 / max 2026-11-19 18:41:00 |
| consult_start_timestamp | TEXT | 347,740 | 17.1% | 1,542,599 | min 2025-11-01 07:35:52 / max 2026-11-19 20:25:13 |
| consult_end_timestamp | TEXT | 347,740 | 17.1% | 1,542,905 | min 2025-11-01 07:45:39 / max 2026-11-19 20:40:27 |
| specialty | TEXT | 0 | 0.0% | 6 | Cardiology & Internal, Dental & Optical, Diagnostics & Lab, General Out-Patient, OB/GYN, Pediatrics |
| booking_channel | TEXT | 0 | 0.0% | 4 | Call_Center, Mobile_App, Walk_In, WhatsApp_Bot |
| appointment_status | TEXT | 0 | 0.0% | 3 | Completed, Left_Without_Seen, No_Show |
| clinic_code | TEXT | 0 | 0.0% | 24 | min CLN-ACC-01 / max cln-nbo-02 |
| city | TEXT | 0 | 0.0% | 7 | Accra, Cairo, Casablanca, Johannesburg, Kigali, Lagos, Nairobi |
| branch_tier | TEXT | 0 | 0.0% | 3 | Diagnostic_Center, Suburban_Satellite, Urban_Flagship |
| consultation_rooms | INTEGER | 0 | 0.0% | 9 | 14, 16, 18, 20, 5, 6, 7, 8, 9 |
| patient_id | TEXT | 0 | 0.0% | 239,849 | (identifier, not shown) |
| birth_year | INTEGER | 0 | 0.0% | 76 | min 1948 / max 2023 |
| gender | TEXT | 42,169 | 2.1% | 4 | F, Female, M, Male |
| distance_km | REAL | 0 | 0.0% | 830 | min 0.5 / max 85.0 |
| insurance_plan | TEXT | 82,075 | 4.0% | 4 | HMO_Corporate, HMO_Retail, National_Health_Scheme, Self_Pay_Cash |

## Key checks

- appointment_id duplicates: 30,000 (0 = valid primary key)
- distinct patients: 239,849
- patients with conflicting birth_year/gender across visits: 89
- clinics with conflicting city/tier/rooms across visits: 0
- cities: Accra, Cairo, Casablanca, Johannesburg, Kigali, Lagos, Nairobi
- scheduled_timestamp range: 01/01/2026 07:00 to 31/12/2025 18:45
- roster duplicates on (roster_date, clinic_code, shift_window): 0
- clinic codes in roster but not ledger: []
- clinic codes in ledger but not roster: ['cln-acc-01', 'cln-acc-02', 'cln-cai-01', 'cln-cmn-01', 'cln-jnb-01', 'cln-jnb-02', 'cln-kgl-01', 'cln-lag-01', 'cln-lag-02', 'cln-lag-03', 'cln-nbo-01', 'cln-nbo-02']
- roster_date range: 2025-11-01 to 2026-11-20