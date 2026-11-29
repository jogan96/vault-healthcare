\# Legacy CSV findings



The three CSVs are clean: every key joins to `raw\_encounter\_ledger`, with no duplicates or missing keys. Full numbers: `legacy\_csv\_overview.md` (run `python src/ingest.py`).



\## Confirmed

\- All appointment keys match 100%: `appt\_ref` (SMS), `encounter\_id` (lab), `visit\_id` (HMO). SMS `patient\_ref` matches `patient\_id` 100%.

\- No duplicate rows or IDs in any file.

\- Lab file uses `;` as separator; `LAB\_ORDER\_ID` renamed to `lab\_order\_id`.

\- Lab `facility\_code` is already upper case and matches all 12 clinics.



\## Things to handle

1\. \*\*Join after deduplicating the ledger.\*\* The ledger has 30,000 duplicate appointment IDs; joining first would copy SMS, lab and HMO records.

2\. \*\*Partial coverage.\*\* SMS covers about 16% of appointments, lab 7%, HMO 4%. Assumption needed: does a missing SMS record mean no reminder was sent?

3\. \*\*No cancellation reply.\*\* `patient\_response` is `CONFIRMED`, `NO\_REPLY` or `RESCHEDULE\_REQ` (6% blank). `RESCHEDULE\_REQ` is the closest signal to a patient not attending.

4\. \*\*Blank vs no reply.\*\* Check whether blank `patient\_response` matches `Undelivered` or `Failed\_DND` messages.



\## Still to check (cleaning task)

\- Time zone of lab timestamps; no `result\_ready\_ts` before `sample\_collected\_ts`.

\- HMO `hmo\_tier` agrees with ledger `insurance\_plan`.

