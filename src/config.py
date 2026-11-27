"""Central file paths so every script and notebook uses the same locations."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_EXTERNAL = ROOT / "data" / "external"
DATA_PROCESSED = ROOT / "data" / "processed"

DB_PATH = DATA_RAW / "healthcare_core.db"
LEGACY_DIR = DATA_RAW / "legacy_lab_and_sms_logs"
SMS_CSV = LEGACY_DIR / "sms_reminder_dispatch.csv"
LAB_CSV = LEGACY_DIR / "diagnostic_lab_turnaround.csv"
HMO_CSV = LEGACY_DIR / "hmo_claims_rejections.csv"
KIOSK_JSONL = DATA_RAW / "triage_kiosk_events.jsonl"
