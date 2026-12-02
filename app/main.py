import json
import sys
from pathlib import Path
from typing import Literal, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))          # lets joblib find src.features
from src.features import make_X, shift_for_hour  # noqa: E402

ART = HERE / "artifacts"
MODEL = joblib.load(ART / "model.joblib")
OPTIONS = json.loads((ART / "options.json").read_text())
SUMMARY = json.loads((ART / "summary.json").read_text())
METRICS = json.loads((ART / "metrics.json").read_text())
CLINICS = {c["clinic_code"]: c for c in OPTIONS["clinics"]}
BASE = OPTIONS["baseline"]

SmsStatus = Literal["No_Record", "Delivered_Confirmed", "Delivered_Reschedule", "Delivered_No_Reply",
                    "Delivered_Response_Missing", "Failed_DND", "Undelivered"]
Weekday = Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

app = FastAPI(title="Vault Healthcare no-show triage (prototype)", version="0.1")


class Appointment(BaseModel):
    clinic_code: str
    specialty: str
    booking_channel: str
    insurance_plan: str
    distance_km: float = Field(ge=0, le=500)
    scheduled_weekday: Weekday
    scheduled_hour: int = Field(ge=7, le=18)
    sms_status: SmsStatus                       # required: every appointment states its reminder record
    prior_visits: Optional[int] = Field(None, ge=0, le=500)
    prior_no_shows: Optional[int] = Field(None, ge=0, le=500)


# Each factor: model columns it covers, and how to show its value
FACTORS = {
    "Booking channel": (["booking_channel"], lambda a: a.booking_channel.replace("_", " ")),
    "Distance to clinic": (["distance_km"], lambda a: f"{a.distance_km:g} km"),
    "Insurance": (["insurance_plan"], lambda a: a.insurance_plan.replace("_", " ")),
    "Specialty": (["specialty"], lambda a: a.specialty),
    "Clinic": (["clinic_code", "city", "branch_tier", "consultation_rooms"], lambda a: a.clinic_code),
    "Day and time": (["scheduled_weekday", "shift_window", "scheduled_hour"],
                     lambda a: f"{a.scheduled_weekday}, {a.scheduled_hour}:00"),
    "Visit history": (["prior_visits", "prior_no_show_rate"],
                      lambda a: f"{a.prior_no_shows or 0} no-shows in {a.prior_visits} visits"),
}


def check(a):
    if a.clinic_code not in CLINICS:
        raise HTTPException(422, f"Unknown clinic_code. Choose one of: {sorted(CLINICS)}")
    for field, key in [("specialty", "specialty"), ("booking_channel", "booking_channel"),
                       ("insurance_plan", "insurance_plan")]:
        if getattr(a, field) not in OPTIONS[key]:
            raise HTTPException(422, f"Unknown {field}. Choose one of: {OPTIONS[key]}")
    if a.prior_no_shows is not None and (a.prior_visits is None or a.prior_no_shows > a.prior_visits):
        raise HTTPException(422, "prior_no_shows cannot be larger than prior_visits (and needs prior_visits).")


def to_frame(a):
    c = CLINICS[a.clinic_code]
    rate = a.prior_no_shows / a.prior_visits if a.prior_visits and a.prior_no_shows is not None else np.nan
    return pd.DataFrame([{
        "specialty": a.specialty, "booking_channel": a.booking_channel, "clinic_code": a.clinic_code,
        "city": c["city"], "branch_tier": c["branch_tier"], "insurance_plan": a.insurance_plan,
        "scheduled_weekday": a.scheduled_weekday, "shift_window": shift_for_hour(a.scheduled_hour),
        "consultation_rooms": c["consultation_rooms"], "distance_km": a.distance_km,
        "scheduled_hour": a.scheduled_hour,
        "prior_visits": np.nan if a.prior_visits is None else a.prior_visits, "prior_no_show_rate": rate}])


def drivers(a, X, p):
    """Which factors push this appointment's risk up: swap each factor for a typical value and compare."""
    rows = [X]
    names = []
    for name, (cols, _) in FACTORS.items():
        if name == "Visit history" and a.prior_visits is None:
            continue
        v = X.copy()
        for c in cols:
            v[c] = BASE[c]
        rows.append(v)
        names.append(name)
    p_typical = MODEL.predict_proba(pd.concat(rows, ignore_index=True))[1:]
    out = [{"factor": n, "value": FACTORS[n][1](a), "effect_points": round(float(p - q) * 100, 1)}
           for n, q in zip(names, p_typical) if p - q >= 0.005]
    return sorted(out, key=lambda d: -d["effect_points"])[:3]


def sms_note(status):
    return {"No_Record": "No SMS record on file. This means undocumented, not necessarily unsent.",
            "Delivered_Response_Missing": "Reminder delivered but no patient response was recorded.",
            "Failed_DND": "Reminder could not reach the patient (do-not-disturb).",
            "Undelivered": "Reminder was not delivered."}.get(status)


def action(tier, status):
    if status == "Delivered_Reschedule":
        return "Patient asked to reschedule: offer a new slot and release this one."
    unreachable = status in ("Failed_DND", "Undelivered")
    if tier == "High":
        if status == "No_Record":
            return "Phone call. Confirm whether a reminder was sent and document it."
        return "Phone call (SMS did not reach the patient)." if unreachable else "Phone call and prepare a waitlist backfill."
    if tier == "Medium":
        if status == "No_Record":
            return "Send a reminder and record it (none on file)."
        return "Phone call (SMS did not reach the patient)." if unreachable else "Send a second reminder 24 hours before."
    return "Document a standard reminder." if status == "No_Record" else "No extra action."


@app.post("/predict")
def predict(a: Appointment):
    """Score one appointment typed into the form. Nothing is stored."""
    check(a)
    X = make_X(to_frame(a))
    p = float(MODEL.predict_proba(X)[0])
    tier = str(MODEL.tier([p])[0])
    return {"no_show_probability": round(p, 3), "risk_tier": tier,
            "suggested_action": action(tier, a.sms_status),
            "top_drivers": drivers(a, X, p),
            "sms_documentation": {"status": a.sms_status, "note": sms_note(a.sms_status)},
            "disclaimer": "Decision support only. The model ranks risk modestly better than chance."}


@app.get("/options")
def options():
    """Values for the form's dropdowns."""
    return {"clinics": [{"code": k, "label": f"{CLINICS[k]['city']} – {k}"} for k in sorted(CLINICS)], "specialty": OPTIONS["specialty"],
            "booking_channel": [b for b in OPTIONS["booking_channel"] if b != "Walk_In"],
            "insurance_plan": OPTIONS["insurance_plan"], "weekday": OPTIONS["weekday"],
            "sms_status": list(SmsStatus.__args__)}


@app.get("/summary")
def summary():
    """Aggregate risk view (test period). No patient-level rows; groups under the minimum size are hidden."""
    return SUMMARY


@app.get("/overview")
def overview():
    """No-shows, waits, congestion and lab turnaround (made by src/make_overview.py)."""
    path = ART / "overview.json"
    return json.loads(path.read_text()) if path.exists() else {"stats": [], "sections": []}


@app.get("/data-quality")
def data_quality():
    """How well SMS reminders are documented."""
    return SUMMARY["sms_data_quality"]


@app.get("/model-info")
def model_info():
    m = METRICS["test"]["gradient_boosting_calibrated"]
    return {"test": m, "rows": METRICS["rows"], "tier_thresholds": MODEL.thresholds,
            "by_group": METRICS["by_group"], "feature_importance": METRICS["feature_importance"],
            "sms_features_in_model": METRICS["with_sms"]}


@app.get("/health")
def health():
    return {"status": "ok"}


app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(HERE / "static" / "index.html")