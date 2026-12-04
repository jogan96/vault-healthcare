# Vault Healthcare

Decision-support tool for outpatient clinics: understanding no-shows, waiting-room congestion and lab turnaround delays across 12 clinics in 7 African cities.

*DaAI Build Lab, Healthcare Track.*

## Repository structure

| Folder | Contents |
| --- | --- |
| `data/raw/` | Original data from Google Drive (not on GitHub) |
| `data/external/` | Public holidays, weather and transport data (not on GitHub) |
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

## Pipeline

The scripts in `src/` run in this order. Each one writes a report to `docs/` (counts only, no patient-level data).

| Step | Script | Output |
| --- | --- | --- |
| 1 | `ingest.py` | Loads the three CSVs; `docs/legacy_csv_overview.md` |
| 2 | `clean.py` | Cleaned ledger; `docs/cleaning_report.md` |
| 3 | `normalise.py` | Patients, clinics and appointments tables; `docs/normalise_report.md` |
| 4 | `parse_kiosk_events.py` | Kiosk events table; `docs/kiosk_events_overview.md` |
| 5 | get_holidays.py | data/external/holidays.csv (public holidays for 7 countries, from the Python holidays package; Eid dates estimated)
| 6 | `build_dataset.py` | `data/processed/analysis_dataset.parquet`; `docs/build_report.md` |
| 7 | get_weather.py (optional, needs internet) | data/external/weather.csv (daily weather, 7 cities; Open-Meteo, CC BY 4.0) |
| 8 | build_dataset.py | data/processed/analysis_dataset.parquet; docs/build_report.md |

Column descriptions are in `docs/data_dictionary.md`. Decisions are in `DECISION_LOG.md`.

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
