import numpy as np
import pandas as pd

TARGET = "is_no_show"

# Model inputs. Gender, age and roster staffing carried no signal in testing, so they are
# left out: the public form then never asks for personal attributes.
CATEGORICAL = ["specialty", "booking_channel", "clinic_code", "city", "branch_tier",
               "insurance_plan", "scheduled_weekday", "shift_window"]
NUMERIC = ["consultation_rooms", "distance_km", "scheduled_hour",
           "prior_visits", "prior_no_show_rate"]
# Not model inputs: only used to check the model treats groups fairly
AUDIT_COLUMNS = ["gender", "age_at_visit"]
# Only used when training with --with-sms (after the leakage check on sms_status)
SMS_CATEGORICAL = ["sms_status"]
SMS_NUMERIC = ["sms_lead_time_hours"]

SMS_STATUSES = ["No_Record", "Delivered_Confirmed", "Delivered_Reschedule", "Delivered_No_Reply",
                "Delivered_Response_Missing", "Failed_DND", "Undelivered", "Record_Other"]


def shift_for_hour(hour):
    """Same rule as the pipeline (clean.py): Morning_07_13 or Afternoon_13_19."""
    return "Morning_07_13" if hour < 13 else "Afternoon_13_19"


def add_sms_status(df):
    """One explicit SMS status per appointment. No_Record means undocumented, not necessarily unsent."""
    df = df.copy()
    has = df["has_sms"].eq(True).to_numpy()
    state = df["sms_delivery_state"].astype("string").str.strip().str.upper()
    resp = df["sms_patient_response"].astype("string").str.strip().str.upper()
    delivered = state.eq("DELIVERED")
    conditions = [~has,
                  state.eq("FAILED_DND"),
                  state.eq("UNDELIVERED"),
                  delivered & resp.eq("CONFIRMED"),
                  delivered & resp.eq("RESCHEDULE_REQ"),
                  delivered & resp.eq("NO_REPLY"),
                  delivered & resp.isna()]
    labels = ["No_Record", "Failed_DND", "Undelivered", "Delivered_Confirmed",
              "Delivered_Reschedule", "Delivered_No_Reply", "Delivered_Response_Missing"]
    masks = [pd.Series(c, index=df.index).fillna(False).to_numpy(dtype=bool) for c in conditions]
    df["sms_status"] = np.select(masks, labels, default="Record_Other")
    return df


def add_patient_history(df):
    """Prior visits and prior no-show rate per patient, from EARLIER appointments only.

    Note: when scoring the day before a visit, outcomes of visits in the last
    24 hours are not yet known. That small gap is ignored in this prototype.
    """
    df = df.copy()
    s = df.sort_values(["scheduled_local", "appointment_id"])
    y = s[TARGET].astype(int)
    g = y.groupby(s["patient_id"])
    prior_visits = g.cumcount()
    prior_no_shows = g.cumsum() - y
    df["prior_visits"] = prior_visits.reindex(df.index)
    df["prior_no_show_rate"] = (prior_no_shows / prior_visits.replace(0, np.nan)).reindex(df.index)
    return df


def feature_columns(include_sms=False):
    cat = CATEGORICAL + (SMS_CATEGORICAL if include_sms else [])
    num = NUMERIC + (SMS_NUMERIC if include_sms else [])
    return cat, num


def make_X(df, include_sms=False):
    """Model input in a fixed column order. Missing columns become blank (the model handles blanks)."""
    cat, num = feature_columns(include_sms)
    X = df.reindex(columns=cat + num).copy()
    for c in cat:
        s = X[c].astype("object")
        X[c] = s.where(s.notna(), np.nan)
    for c in num:
        X[c] = pd.to_numeric(X[c], errors="coerce").astype(float)
    return X


class RiskModel:
    """Fitted pipeline + probability calibrator + tier thresholds, saved as one file."""

    def __init__(self, pipeline, calibrator, thresholds, cat_cols, num_cols):
        self.pipeline = pipeline
        self.calibrator = calibrator
        self.thresholds = thresholds
        self.cat_cols = cat_cols
        self.num_cols = num_cols

    @property
    def columns(self):
        return self.cat_cols + self.num_cols

    def predict_proba(self, X):
        """Calibrated no-show probability for each row of X."""
        raw = self.pipeline.predict_proba(X.reindex(columns=self.columns))[:, 1]
        return self.calibrator.predict(raw)

    def tier(self, proba):
        proba = np.asarray(proba)
        return np.where(proba >= self.thresholds["high"], "High",
                        np.where(proba >= self.thresholds["medium"], "Medium", "Low"))