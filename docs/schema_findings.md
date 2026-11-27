\# Schema findings: healthcare\_core.db



Run `python src/explore\_schema.py` to regenerate `schema\_overview.md`.



\## Data quality issues found

| # | Issue | Evidence | Planned fix |

| --- | --- | --- | --- |

| 1 | Duplicate appointments | 2,030,000 rows, 2,000,000 unique appointment\_id (30,000 duplicates) | Check exact vs conflicting duplicates; define keep rule |

| 2 | Clinic code casing | 24 codes in ledger = 12 codes in upper and lower case; roster upper case only | Convert to upper case |

| 3 | Mixed timestamp formats | scheduled\_timestamp is DD/MM/YYYY HH:MM; other timestamps ISO | Parse with dayfirst=True; log parse failures |

| 4 | Inconsistent gender labels | F, Female, M, Male; 2.1% null | Map to F/M; nulls to Unknown |

| 5 | Conflicting patient details | 89 patients with differing birth\_year/gender across visits | Re-check after fix 4; then most frequent value |

| 6 | Missing insurance\_plan | 4.0% null | Keep as Unknown; note in decision log |



\## Context

\- 7 cities in 7 countries: Accra, Cairo, Casablanca, Johannesburg, Kigali, Lagos, Nairobi. Clinics span four time zones.

\- Date range: 2025-11-01 to 2026-11-20.

\- Shifts: Morning\_07\_13 and Afternoon\_13\_19; some consultations end after 19:00.

\- Roster is clean: no duplicates or nulls on (roster\_date, clinic\_code, shift\_window).



\## Keys and relationships

| Source | Column | Links to raw\_encounter\_ledger |

| --- | --- | --- |

| sms\_reminder\_dispatch.csv | appt\_ref / patient\_ref | appointment\_id / patient\_id |

| diagnostic\_lab\_turnaround.csv | encounter\_id / facility\_code | appointment\_id / clinic\_code |

| hmo\_claims\_rejections.csv | visit\_id | appointment\_id |

| triage\_kiosk\_events.jsonl | appointment\_id / metadata clinic code | appointment\_id / clinic\_code |

| clinic\_capacity\_roster | clinic\_code + roster\_date + shift\_window | clinic\_code + date and shift of scheduled\_timestamp |



\## Still to check

| Item | Source | When |

| --- | --- | --- |

| Time zone of ledger timestamps (local per clinic, or one standard?) | raw\_encounter\_ledger | Cleaning task |

| Clinic conflicts after upper-casing clinic\_code (current 0 was measured on mixed-case codes) | raw\_encounter\_ledger | Cleaning task |

| Appointments scheduled outside 07:00 to 19:00 shifts | raw\_encounter\_ledger | Cleaning task |

| Null check-in and consult timestamps match No\_Show / Left\_Without\_Seen status | raw\_encounter\_ledger | Cleaning task |

| Semicolon delimiter and upper-case LAB\_ORDER\_ID | diagnostic\_lab\_turnaround.csv | CSV ingestion |

| facility\_code casing matches clinic\_code | diagnostic\_lab\_turnaround.csv | CSV ingestion |

| appt\_ref, encounter\_id, visit\_id formats match appointment\_id | All three CSVs | CSV ingestion |

| Nested metadata, tz\_offset conversion, clinic code match | triage\_kiosk\_events.jsonl | JSONL parsing |

| Left\_Without\_Seen vs LWBS\_EXIT\_DETECTED agreement | Ledger + kiosk | JSONL parsing |

