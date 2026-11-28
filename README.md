# Vault Healthcare



Decision-support tool for outpatient clinics: understanding no-shows, waiting-room congestion and lab turnaround delays across 12 clinics in 7 African cities.



\*DaAI Build Lab — Healthcare Track.\*



\## Repository structure



| Folder | Contents |

| --- | --- |

| `data/raw/` | Original data from Google Drive (not on GitHub) |

| `data/external/` | Public holidays, weather and transport data (not on GitHub) |

| `data/processed/` | Cleaned, analysis-ready data (not on GitHub) |

| `docs/` | Schema findings and documentation |

| `notebooks/` | Exploratory analysis |

| `src/` | Data pipeline code |

| `app/` | Streamlit app |

## Before you start



You need:

\- \*\*Git\*\*: check with `git --version`. If it's not recognised, install it from \[git-scm.com](https://git-scm.com), then reopen your terminal.

\- \*\*Python 3.10 or newer\*\*: check with `python --version`. If needed, install from \[python.org](https://www.python.org) and tick \*\*"Add python.exe to PATH"\*\* during setup.

\- \*\*Access to the team Google Drive\*\* for the data files.



\## Setup



\*\*1. Clone the repo\*\*

```

git clone https://github.com/jogan96/vault-healthcare.git

cd vault-healthcare

```



\*\*2. Add the data.\*\* Download the files from the team Google Drive into `data/raw/`:

```

data/raw/healthcare\_core.db

data/raw/triage\_kiosk\_events.jsonl

data/raw/legacy\_lab\_and\_sms\_logs/diagnostic\_lab\_turnaround.csv

data/raw/legacy\_lab\_and\_sms\_logs/hmo\_claims\_rejections.csv

data/raw/legacy\_lab\_and\_sms\_logs/sms\_reminder\_dispatch.csv

```

Data files are kept out of GitHub by `.gitignore`.



\*\*3. Set up Python\*\* (3.10 or newer)

```

python -m venv .venv

.venv\\Scripts\\Activate.ps1        # Windows

source .venv/bin/activate         # Mac / Linux

python -m pip install -r requirements.txt

```

On Windows, if activation fails with "running scripts is disabled", run this once:

`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`



\*\*4. Check it works\*\*

```

python src/explore\_schema.py

```

This should print `Written: .../docs/schema\_overview.md`.



\## Team workflow



Before starting each task:

```

git checkout main

git pull

git checkout -b your-task-name

```

Then commit, push and open a pull request. Hawa reviews and merges. Never push straight to `main`.

