# HOPES Triage

Decision-support tool for outpatient clinics: understanding no-shows, waiting-room congestion and lab turnaround delays across 12 clinics in 7 African cities.

*DaAI Build Lab, Healthcare Track.*

## Links

- **Live app:** [HOPES Triage](https://hopes-triage.streamlit.app/). It may take a minute to wake up if nobody has used it recently.
- **Key findings report (5 slides):** [docs/findings_report.pdf](docs/findings_report.pdf)
- **Walkthrough video:** [Watch the video](https://drive.google.com/file/d/1bWvDl8I-1SCJWUJtszqtXS3c9CNIQwwN/view?usp=sharing)

## The problem

Outpatient clinics across 12 sites in 7 African cities lose capacity when patients miss appointments: about 1 in 5 booked appointments is a no-show. At the same time, waiting rooms get congested and lab results come back slowly, which delays care and frustrates patients and staff. Clinics need a clear view of where these problems happen and a way to spot which appointments are most at risk of a no-show.

## Key findings

**No-shows** (`docs/noshow_eda_report.md`)

- **About 1 in 5 booked appointments is a no-show:** 21.2%, or about 322,700 of 1,519,953 booked appointments (walk-ins excluded).
- **Distance matters most:** patients living more than 15 km away miss about 31% of appointments, compared with about 19% for those closer.
- **Booking channel:** call-centre bookings have the highest no-show rate (26.2%), compared with about 19% for the app and WhatsApp.
- **Payment:** self-pay patients miss 24.9%, compared with about 20% for patients with insurance or the national scheme.
- **Reminder timing:** reminders sent 72 hours ahead are linked to more no-shows (25.4%) than those sent 2–48 hours ahead (about 16%). Only about 16% of appointments have an SMS record, so this is a pattern, not proof.
- **No clear effect:** day of the week, public holidays, rainy days. No-show rates were also about the same whether an SMS reminder was delivered or not (about 17%).

**Operations**

- **Waits overall:** the typical wait before seeing a doctor is 65 min, and 9 in 10 patients wait less than 111 min.
- **Morning rush:** at urban flagship clinics, the morning shift wait is nearly double (90 min vs 47–51 min at other branches and shifts), and 88% of all walkouts (patients who leave without being seen) happen there: 9,069 of 10,335.
- **Lab delays:** during analyser downtime, lab results take about three times longer (typically 37 min normally vs 112 min during downtime). This happens across all clinic tiers and specialties.
- **Kiosk queues:** 25% of kiosk check-ins go over the queue threshold (62,212 of 249,457), but this isn't linked to longer waits. Kiosk data covers 12% of visits.
- **No effect on waits:** insurance (HMO) verification at the kiosk, weather and public holidays.

## Recommendations

- **Support patients who live far away:** call them before their appointment, or offer telehealth follow-ups where suitable.
- **Confirm call-centre bookings:** add a confirmation step or follow-up call for appointments booked by phone.
- **Test shorter reminder timing:** trial reminders sent 24–48 hours ahead instead of 72, and compare no-show rates.
- **Make it easy to cancel or reschedule:** let patients reply to the SMS reminder (or call a simple line) to cancel or move their appointment, so the slot can be offered to someone else.
- **Use the triage tool daily:** flag high-risk appointments each morning so staff can follow up first.
- **Spread the morning load:** stagger morning appointment slots, and add staff to morning shifts at urban flagship clinics.
- **Prevent lab breakdowns:** schedule regular equipment maintenance and agree a backup plan (spare equipment or a partner lab) for when machines fail.
- **Capture and share the right data:** check whether booking systems already store booking dates and cancellations and include them in shared data; where they don't, record them automatically for app and WhatsApp bookings and make them mandatory fields, log every SMS reminder, train call-centre and front-desk staff to record bookings consistently, and name a data owner for data quality.

## The product

HOPES Triage is a web app with two tabs.

**Overview:** a dashboard of no-shows, waits, walkouts, congestion and lab result times, with a one-line takeaway per section. Orange-red bars mark the groups that stand out.

**Triage:** enter one appointment's details and click **Check risk** to see its risk tier, a suggested action, and the main factors behind the score. No names or IDs are needed, and nothing entered is saved.

![Overview tab](docs/images/overview.png)
![Triage tab](docs/images/triage.png)

## Data sources

| Source | What it contains |
|---|---|
| healthcare_core.db | Appointments, patients and clinics (12 clinics, 7 cities) |
| triage_kiosk_events.jsonl | Kiosk check-in and queue events, used for waiting times |
| diagnostic_lab_turnaround.csv | Lab test orders and result times |
| hmo_claims_rejections.csv | Insurance (HMO) claim rejections |
| sms_reminder_dispatch.csv | SMS reminders sent and their delivery status |
| Public holidays (external) | Python holidays package, 7 countries; Eid dates estimated |
| Daily weather (external) | Open-Meteo archive, 7 cities (CC BY 4.0, non-commercial use) |

The five provided files are shared through the team's restricted Google Drive and are never committed to GitHub.

## Pipeline

Run these scripts in order from the repo root (for example, `python src/ingest.py`). Each one writes its output for the next step.

| Step | Script | Output |
|---|---|---|
| 1 | `ingest.py` | Loads the three CSVs; `docs/legacy_csv_overview.md` |
| 2 | `clean.py` | Cleaned ledger; `docs/cleaning_report.md` |
| 3 | `normalise.py` | Patients, clinics and appointments tables; `docs/normalise_report.md` |
| 4 | `parse_kiosk_events.py` | Kiosk events table; `docs/kiosk_events_overview.md` |
| 5 | `get_holidays.py` | `data/external/holidays.csv` (public holidays for 7 countries, from the Python holidays package; Eid dates estimated) |
| 6 | `get_weather.py` (optional, needs internet) | `data/external/weather.csv` (daily weather, 7 cities; Open-Meteo, CC BY 4.0) |
| 7 | `build_dataset.py` | `data/processed/analysis_dataset.parquet`; `docs/build_report.md` |
| 8 | `make_overview.py` | `app/artifacts/overview.json` (aggregate tables for the Overview tab; groups under 30 hidden) |
| 9 | `train.py` | `app/artifacts/` (model, risk thresholds, model summary); `docs/model_report.md` |
| 10 | `model_card.py` (optional) | `docs/model_privacy_summary.md` (what the model file contains, for the privacy review) |

Re-running the pipeline refreshes every number in the app.

Column descriptions are in `docs/data_dictionary.md`. Decisions are in `DECISION_LOG.md`.

## The model

The model estimates how likely a booked appointment is to be a no-show, so staff can decide who to contact first. It supports staff decisions; it doesn't replace them.

- **Method:** gradient boosting (scikit-learn `HistGradientBoostingClassifier`) with isotonic calibration, so scores read as probabilities.
- **Risk tiers:** High = top 10% of risk scores (0.287 and above), Medium = next 20% (0.225 and above), Low = the rest. Each tier comes with a suggested action.
- **Inputs (known at booking):** booking channel, insurance plan, distance to clinic, specialty, clinic, weekday and hour, shift, and (optional) earlier visits and no-shows.
- **Left out on purpose:** age and gender (kept out for fairness; used only to check the model treats groups equally), roster staffing, public holidays and weather (no effect found), SMS reminder fields (incomplete records; used for suggested actions only), and anything recorded after arrival (it would give away the answer).
- **Evaluation:** time-based split: trained on 911,980, validated on 304,007 and tested on 303,966 later appointments. Ranking score (ROC-AUC) 0.59, where 0.5 is chance; PR-AUC 0.28 against a 0.21 base rate. The top 10% of risk scores catch about 16% of no-shows, 1.6 times better than random. Accuracy is similar across gender, insurance, branch type and age bands.
- **Main drivers:** distance (risk jumps beyond 15 km), booking channel (call centre) and payment type (self-pay).

Full details: [docs/model_report.md](docs/model_report.md) · Privacy check: [docs/model_privacy_summary.md](docs/model_privacy_summary.md)

## Limitations

- **No cancelled status.** The data doesn't separate cancellations from no-shows, so some "no-shows" may have been cancelled in advance.
- **No booking date.** We can't measure how far ahead appointments were booked (lead time), which is a known driver of no-shows.
- **Limited SMS records.** Only about 16% of appointments have an SMS record. A missing record is treated as "no reminder sent" (DE-12).
- **Estimated holiday dates.** Eid dates are estimated from the lunar calendar and can differ by a day between countries.
- **Approximate weather.** One weather point per city, and rainy days may be over-counted.
- **Modest model score.** The risk model is only modestly better than chance (AUC 0.59). It supports staff decisions but shouldn't replace them.
- **Small groups hidden.** Groups with fewer than 30 appointments are hidden in the app to protect privacy, so some clinic-level detail isn't shown.

## Future improvements

- **Better data from clinics:** record cancellations as a separate status, and record the date each appointment was booked.
- **A stronger model:** add booking lead time, cancellation history and full visit history as inputs.
- **Weather forecasts:** use a forecast feed so upcoming appointments can be scored with expected weather.
- **Automatic refresh:** connect the pipeline to the live clinic database and run it on a schedule, so the app stays up to date.
- **Daily risk list:** connected securely to the clinic's booking system, rank each day's appointments by no-show risk, with filters by clinic and date, so staff know who to contact first. This would need data minimisation (only the fields the model uses), role-based access, patient privacy and consent safeguards, and staff making the final decision on any follow-up.
- **Richer dashboard:** show the number of appointments behind each percentage, and add filters by clinic, date range and specialty, so managers can see the scale and focus on their own clinic.


## Privacy, ethics and fairness

HOPES Triage is a decision-support prototype built using the DaAI Build Lab case-study data. The app does not require patient names or IDs when checking an appointment's risk, and user-entered information is not saved. The underlying data files are kept in the team's restricted Google Drive and are not committed to GitHub. Aggregate groups with fewer than 30 appointments are hidden in the app.

The model uses factors such as booking channel, insurance plan and distance to clinic, which may reflect wider socioeconomic differences. Its predictive performance is modest (ROC-AUC 0.59), so risk scores should support staff judgement, not determine whether a patient receives care.


### Initial qualitative fairness review

Live-app testing examined how booking channel, distance, insurance type, specialty, clinic and reminder status affected predicted risk scores. Booking channel and distance produced noticeable changes in some scenarios, while the limited specialty and clinic comparisons did not establish consistent patterns.

This was an exploratory review, not a formal statistical fairness audit. Further evaluation should examine model performance, false positives and false negatives across relevant patient groups and clinic settings.

Any real-world deployment would require appropriate access controls, patient privacy and consent safeguards, ongoing fairness monitoring and human oversight.

See [DECISION_LOG.md](DECISION_LOG.md) for detailed findings.


## Repository structure

| Folder | Contents |
| --- | --- |
| `data/raw/` | Original data from Google Drive (not on GitHub) |
| `data/external/` | Public holidays and weather data (not on GitHub) |
| `data/processed/` | Cleaned, analysis-ready data (not on GitHub) |
| `docs/` | Data findings, reports and the data dictionary |
| `notebooks/` | Exploratory analysis |
| `src/` | Data pipeline code |
| `app/` | Streamlit app |

## Before you start

You need:

- **Git**: check with `git --version`. If it's not recognised, install it from [git-scm.com](https://git-scm.com), then reopen your terminal.
- **Python 3.10 to 3.12**: check with `python --version`. Newer versions may not install the pinned packages. If needed, install it from [python.org](https://www.python.org) and tick **"Add python.exe to PATH"** during setup.
- **Access to the team Google Drive** for the data files.

## Setup

**1. Clone the repo**

```
git clone https://github.com/jogan96/vault-healthcare.git
cd vault-healthcare
```

**2. Add the data.** Download the files from Google Drive into `data/raw/`:

```
data/raw/healthcare_core.db
data/raw/triage_kiosk_events.jsonl
data/raw/legacy_lab_and_sms_logs/diagnostic_lab_turnaround.csv
data/raw/legacy_lab_and_sms_logs/hmo_claims_rejections.csv
data/raw/legacy_lab_and_sms_logs/sms_reminder_dispatch.csv
```

Never edit these files. Open them in Notepad if you want to look; Excel can change them when saving.

**3. Set up Python**

```
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On Mac or Linux, activate with `source .venv/bin/activate` instead. On Windows, if activation fails with "running scripts is disabled", run this once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**4. Check it works**

```
python src/explore_schema.py
```

This should print `Written: .../docs/schema_overview.md`.

## Run the app locally

Complete the **Setup** steps first (with `.venv` activated). The app uses the files already in `app/artifacts/`, so you don't need the data files to run it.

1. From the repo folder, run:

   ```
   python -m streamlit run app/streamlit_app.py
   ```

2. The app opens in your browser, usually at `http://localhost:8501`.
3. To stop it, press `Ctrl + C` in the terminal.

> **First-time Streamlit setup:** you may be asked for your email. Just press Enter to skip.

> **Troubleshooting:** if you see a "module not found" error, run `pip install -r requirements.txt` (Python 3.10 to 3.12).

## Working with data safely

The analysis dataset combines `patient_id` with age, gender, city, distance and specialty, so it could help identify patients. Data is never committed to this repository.

- Save data files only in `data/raw/`, `data/external/` or `data/processed/`, which `.gitignore` protects.
- Clear notebook outputs before committing, or only show counts and charts, never raw rows.
- Before every commit, run `git status` and check no `.csv` or `.parquet` files are listed.
- Share data only through the team's restricted Google Drive.

## Team workflow

Every task gets its own branch and pull request (PR). Never push straight to `main`.

**1. Start from the latest `main` and make a branch**

```
git checkout main
git pull
git checkout -b your-task-name
```

**2. Do your work, then check what changed**

```
git status
```

Make sure no `.csv`, `.parquet` or `.db` files are listed. Clear notebook outputs first (Kernel → Restart & Clear Output).

**3. Commit and push your branch**

```
git add path/to/your/file
git commit -m "Short description of the change"
git push -u origin your-task-name
```

**4. Open a pull request on GitHub.** Pushing alone is not enough.

- Go to the repo on GitHub and click **Compare & pull request** (or **Pull requests → New pull request**, with base `main` and compare your branch).
- Add a clear title and 2–3 lines on what changed, plus `Closes #N` for the task's issue.
- Add reviewers: Hawa (and Sewa for anything touching data or privacy).
- Click **Create pull request**.

**5. Wait for review.** Hawa reviews and merges. Nobody merges their own PR (Hawa's are merged by Jessica or Sewa). After merging, delete your branch.

## Team

| Name | Role | GitHub |
|---|---|---|
| Jessica | Team Lead and Data Engineer | [@jogan96](https://github.com/jogan96) |
| Hawa | Data Analyst (No-shows) and Repository Manager | [@Hawa-Hardy](https://github.com/Hawa-Hardy) |
| Stella | Data Analyst (Operations) and Video Lead | [@Pee-Lagho](https://github.com/Pee-Lagho) |
| Sewa | AI Governance, Privacy and Fairness; Decision Log Owner | [@sewaesque](https://github.com/sewaesque) |
| Paul | Machine Learning Engineer (Prototype and Model) | [@Emakporpaul](https://github.com/Emakporpaul) |

## Credits and licences

- **Data:** provided by the DaAI Build Lab for the Healthcare Track.
- **Weather:** [Open-Meteo](https://open-meteo.com/) historical weather API, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Used for non-commercial purposes.
- **Public holidays:** the [holidays](https://github.com/vacanza/holidays) Python package (MIT licence).
- **Tools:** Python (pandas, scikit-learn, statsmodels, Plotly), Jupyter, SQLite, Streamlit, Git and GitHub. See `requirements.txt` for the full list.

## Decision log

Every data, metric and design decision is recorded in [DECISION_LOG.md](DECISION_LOG.md), with alternatives and rationale.
