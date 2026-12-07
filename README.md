# HOPES Triage

Decision-support tool for outpatient clinics: understanding no-shows, waiting-room congestion and lab turnaround delays across 12 clinics in 7 African cities.

*DaAI Build Lab, Healthcare Track.*

## Links

<!-- Paul: live app link (Streamlit) – note the app may take a moment to wake up -->
<!-- Stella: walkthrough video link -->

## The problem

Outpatient clinics across 12 sites in 7 African cities lose capacity when patients miss appointments: about 1 in 5 booked appointments is a no-show. At the same time, waiting rooms get congested and lab results come back slowly, which delays care and frustrates patients and staff. Clinics need a clear view of where these problems happen and a way to spot which appointments are most at risk of a no-show.

## Key findings

**No-shows** (Hawa, `docs/noshow_eda_report.md`)

- **About 1 in 5 booked appointments is a no-show** (21.2%, walk-ins excluded).
- **Distance matters most.** Patients living more than 15 km away miss about 31% of appointments, compared with about 19% for those closer.
- **Booking channel:** appointments booked through the call centre have the highest no-show rate (26.2%).
- **Payment:** self-pay patients miss more often (24.9%).
- **Reminder timing:** SMS reminders sent 72 hours ahead are linked to a higher no-show rate (25.4%).
- **No clear effect** from public holidays or rainy days, or from whether an SMS was delivered.

**Operations** (Stella)
- **Morning rush:** waiting times roughly double during morning shifts, especially at urban flagship clinics, and more patients leave without being seen.
- **Lab delays:** lab turnaround time doubles when equipment breaks down. This happens across all clinic tiers and specialties.
- **Kiosk verification** doesn't affect waiting time (checked with both the median and the 90th percentile).
- **No clear effect** from weather or public holidays on waiting time.

## Recommendations

- **Support patients who live far away:** call them before their appointment, or offer telehealth follow-ups where suitable.
- **Confirm call-centre bookings:** add a confirmation step or follow-up call for appointments booked by phone.
- **Test shorter reminder timing:** trial reminders sent 24–48 hours ahead instead of 72, and compare no-show rates.
- **Make it easy to cancel or reschedule:** let patients reply to the SMS reminder (or call a simple line) to cancel or move their appointment, so the slot can be offered to someone else.
- **Use the triage tool daily:** flag high-risk appointments each morning so staff can follow up first.
- **Spread the morning load:** stagger morning appointment slots, and add staff to morning shifts at urban flagship clinics.
- **Prevent lab breakdowns:** schedule regular equipment maintenance and agree a backup plan (spare equipment or a partner lab) for when machines fail.

## The product

<!-- Paul: what the Overview and Triage tabs do (2–3 lines each), plus one screenshot of each -->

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

Re-running the pipeline refreshes every number in the app.

Column descriptions are in `docs/data_dictionary.md`. Decisions are in `DECISION_LOG.md`.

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
- **Python 3.10 or newer**: check with `python --version`. If needed, install it from [python.org](https://www.python.org) and tick **"Add python.exe to PATH"** during setup.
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

1. Within the terminal, run:
```
python -m streamlit run app/streamlit_app.py
```

2. The terminal will print a local URL and the app opens in your browser, usually `http://localhost:8501`

3. To quit the app, within the terminal press `Ctrl + c` on your keyboard.

> **First-time Streamlit setup:** If it is your first time using Streamlit you may be asked to input your email for helpful emails and promotions. Just press Enter to leave that blank.

> **Troubleshoot:** Make sure to install the necessary code using either the requirements file:
```
pip install -r requirements.txt
```

or by specifically downloading Streamlit with pip:

```
pip install streamlit
```

## The model

<!-- Paul: what it predicts, score (AUC 0.59), gender and age excluded (fairness check only); link to docs/model_report.md -->

## Working with data safely

The analysis dataset combines `patient_id` with age, gender, city, distance and specialty, so it could help identify patients. Data is never committed to this repository.

- Save data files only in `data/raw/`, `data/external/` or `data/processed/`, which `.gitignore` protects.
- Clear notebook outputs before committing, or only show counts and charts, never raw rows.
- Before every commit, run `git status` and check no `.csv` or `.parquet` files are listed.
- Share data only through the team's restricted Google Drive.

## Privacy, ethics and fairness

<!-- Sewa: add one line on the fairness review once it's done -->

## Limitations

- **No cancelled status.** The data doesn't separate cancellations from no-shows, so some "no-shows" may have been cancelled in advance.
- **No booking date.** We can't measure how far ahead appointments were booked (lead time), which is a known driver of no-shows.
- **Limited SMS records.** Only about 16% of appointments have an SMS record. A missing record is treated as "no reminder sent" (DE-12).
- **Estimated holiday dates.** Eid dates are estimated from the lunar calendar and can differ by a day between countries.
- **Approximate weather.** One weather point per city, and rainy days may be over-counted.
- **Modest model score.** The risk model is only modestly better than chance (AUC 0.59). It supports staff decisions but shouldn't replace them.
- **Small groups hidden.** Groups with fewer than 30 appointments are hidden in the app to protect privacy, so some clinic-level detail isn't shown.

<!-- Team: add any limitations you found in your own work -->

## Future improvements

- **Better data from clinics:** record cancellations as a separate status, and record the date each appointment was booked.
- **A stronger model:** add booking lead time, cancellation history and full visit history as inputs.
- **Weather forecasts:** use a forecast feed so upcoming appointments can be scored with expected weather.
- **Automatic refresh:** connect the pipeline to the live clinic database and run it on a schedule, so the app stays up to date.

<!-- Team: add any improvements you'd suggest from your own work -->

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
| Paul | AI Scientist (Prototype and Model) | [@Emakporpaul](https://github.com/Emakporpaul) |

## Credits and licences

- **Data:** provided by the DaAI Build Lab for the Healthcare Track.
- **Weather:** [Open-Meteo](https://open-meteo.com/) historical weather API, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Used for non-commercial purposes.
- **Public holidays:** the [holidays](https://github.com/vacanza/holidays) Python package (MIT licence).
- **Tools:** Python (pandas, scikit-learn, statsmodels, Plotly), Jupyter, SQLite, Streamlit, Git and GitHub. See `requirements.txt` for the full list.

## Decision log

Every data, metric and design decision is recorded in [DECISION_LOG.md](DECISION_LOG.md), with alternatives and rationale.