**NOTE:** Decisions on how to handle these findings are recorded in `DECISION\\\_LOG.md`.



**# Schema findings: healthcare\_core.db (SQL)**

The database has two tables: `raw\_encounter\_ledger` (2,030,000 visits) and `clinic\_capacity\_roster` (9,240 shifts). The roster is clean. The ledger has six problems to fix before analysis.



To regenerate the full column summary, run `python src/explore\_schema.py` (it writes `schema\_overview.md`).



**## Problems found in the ledger**

1\. \*\*Duplicate visits.\*\* 30,000 appointment IDs appear more than once.

&#x20;  \*Fix:\* keep one row per appointment (rule to be set after checking the duplicates).

2\. \*\*Clinic codes in two cases.\*\* The 12 clinics appear as 24 codes, e.g. `CLN-LAG-01` and `cln-lag-01`.

&#x20;  \*Fix:\* convert to upper case to match the roster.

3\. \*\*Two date formats.\*\* `scheduled\_timestamp` is day/month/year (`31/12/2025 18:45`); the other timestamps are year-month-day.

&#x20;  \*Fix:\* read it as day-first.

4\. \*\*Gender written four ways.\*\* `F`, `Female`, `M`, `Male`; 2.1% blank.

&#x20;  \*Fix:\* use `F` and `M`; blanks become `Unknown`.

5\. \*\*89 patients with conflicting details.\*\* Their birth year or gender differs between visits.

&#x20;  \*Fix:\* re-check after fixing gender; then use each patient's most common value.

6\. \*\*Missing insurance plan.\*\* 4% of visits are blank.

&#x20;  \*Fix:\* label as `Unknown`.



**## Useful context**

\- \*\*Locations:\*\* 7 cities in 7 countries (Accra, Cairo, Casablanca, Johannesburg, Kigali, Lagos, Nairobi), across 4 time zones.

\- \*\*Dates:\*\* 1 Nov 2025 to 20 Nov 2026.

\- \*\*Shifts:\*\* morning 07:00–13:00 and afternoon 13:00–19:00. Some consultations finish after 19:00.



**## How the data sources link**

7\. Every source links back to the ledger's `appointment\_id`, but each uses a different name for it:



| Source | Appointment key | Other link |

| --- | --- | --- |

| SMS reminders | `appt\_ref` | `patient\_ref` = `patient\_id` |

| Lab turnaround | `encounter\_id` | `facility\_code` = `clinic\_code` |

| HMO claims | `visit\_id` | |

| Kiosk events | `appointment\_id` | clinic code inside `metadata` |

| Capacity roster | none | `clinic\_code` + date + shift |



**## Still to check**

\*\*In the ledger (cleaning task):\*\*

\- What time zone the timestamps are in.

\- Clinic details still match after fixing the code casing.

\- Appointments booked outside 07:00–19:00.

\- Blank check-in times line up with no-shows and walkouts.



\*\*In the other files (ingestion tasks):\*\*

\- Lab CSV: semicolon separator, upper-case `LAB\_ORDER\_ID`, clinic code casing.

\- All three CSVs: appointment keys use the same format as `appointment\_id`.

\- Kiosk JSONL: nested `metadata`, time zone conversion, walkout events vs `Left\_Without\_Seen`.

