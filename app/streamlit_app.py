import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))                      # lets joblib find src.features
from src.features import make_X, shift_for_hour  # noqa: E402

ART = HERE / "artifacts"
TEAL, AMBER, CORAL = "#2A9D8F", "#F2A541", "#E76F51"
ARTIFACT_FILES = ["model.joblib", "options.json", "summary.json", "metrics.json", "overview.json"]
TIER_COLOR = {"High": "red", "Medium": "orange", "Low": "green"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
# What staff see for each reminder status (the codes stay the same inside the model and files)
SMS_LABELS = {"No_Record": "Not sent", "Failed_DND": "Failed to deliver (do not disturb)",
              "Undelivered": "Failed to deliver", "Delivered_Confirmed": "Delivered, patient confirmed",
              "Delivered_Reschedule": "Delivered, patient asked to reschedule",
              "Delivered_No_Reply": "Delivered, no reply",
              "Delivered_Response_Missing": "Delivered, response not recorded"}

st.set_page_config(page_title="HOPES Triage", page_icon="🩺", layout="wide")


@st.cache_resource
def load_artifacts(stamp):   # stamp = file modification times, so changed files are re-read
    def read(name):
        path = ART / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    model = joblib.load(ART / "model.joblib") if (ART / "model.joblib").exists() else None
    return model, read("options.json"), read("summary.json"), read("metrics.json"), read("overview.json")


MODEL, OPTIONS, SUMMARY, METRICS, OVERVIEW = load_artifacts(
    tuple((ART / n).stat().st_mtime_ns if (ART / n).exists() else 0 for n in ARTIFACT_FILES))
if MODEL is None or OPTIONS is None:
    st.error("Model files not found in app/artifacts. Run `python src/train.py` first.")
    st.stop()
CLINICS = {c["clinic_code"]: c for c in OPTIONS["clinics"]}
CLINIC_NAME = {code: f"{c['city']} – {code}" for code, c in CLINICS.items()}
BASE = OPTIONS["baseline"]

# prediction
FACTORS = {   # factor: (model columns it covers, how to show its value)
    "Booking channel": (["booking_channel"], lambda a: a["booking_channel"].replace("_", " ")),
    "Distance to clinic": (["distance_km"], lambda a: f"{a['distance_km']:g} km"),
    "Insurance": (["insurance_plan"], lambda a: a["insurance_plan"].replace("_", " ")),
    "Specialty": (["specialty"], lambda a: a["specialty"]),
    "Clinic": (["clinic_code", "city", "branch_tier", "consultation_rooms"], lambda a: a["clinic_code"]),
    "Day and time": (["scheduled_weekday", "shift_window", "scheduled_hour"],
                     lambda a: f"{a['scheduled_weekday']}, {a['scheduled_hour']}:00"),
    "Visit history": (["prior_visits", "prior_no_show_rate"],
                      lambda a: f"{a['prior_no_shows'] or 0} no-shows in {a['prior_visits']} visits"),
}


def to_frame(a):
    c = CLINICS[a["clinic_code"]]
    visits, shows = a["prior_visits"], a["prior_no_shows"]
    rate = shows / visits if visits and shows is not None else np.nan
    return pd.DataFrame([{
        "specialty": a["specialty"], "booking_channel": a["booking_channel"], "clinic_code": a["clinic_code"],
        "city": c["city"], "branch_tier": c["branch_tier"], "insurance_plan": a["insurance_plan"],
        "scheduled_weekday": a["scheduled_weekday"], "shift_window": shift_for_hour(a["scheduled_hour"]),
        "consultation_rooms": c["consultation_rooms"], "distance_km": a["distance_km"],
        "scheduled_hour": a["scheduled_hour"], "prior_visits": np.nan if visits is None else visits,
        "prior_no_show_rate": rate}])


def drivers(a, X, p):
    """Which factors push this appointment's risk up: swap each factor for a typical value and compare."""
    rows, names = [X], []
    for name, (cols, _) in FACTORS.items():
        if name == "Visit history" and a["prior_visits"] is None:
            continue
        v = X.copy()
        for col in cols:
            v[col] = BASE[col]
        rows.append(v)
        names.append(name)
    typical = MODEL.predict_proba(pd.concat(rows, ignore_index=True))[1:]
    out = [{"factor": n, "value": FACTORS[n][1](a), "points": round(float(p - q) * 100, 1)}
           for n, q in zip(names, typical) if p - q >= 0.005]
    return sorted(out, key=lambda d: -d["points"])[:3]


def sms_note(status):
    return {"No_Record": "Not sent: no reminder has been sent for this appointment.",
            "Delivered_Response_Missing": "Delivered, but no patient response was recorded.",
            "Failed_DND": "Failed to deliver: the patient is on do-not-disturb.",
            "Undelivered": "Failed to deliver: the reminder did not reach the patient."}.get(status)


def action(tier, status):
    if status == "Delivered_Reschedule":
        return "Patient asked to reschedule: offer a new slot and release this one."
    unreachable = status in ("Failed_DND", "Undelivered")
    if tier == "High":
        if status == "No_Record":
            return "Phone call now. No reminder was sent: call, then record it."
        return "Phone call (SMS did not reach the patient)." if unreachable else "Phone call and prepare a waitlist backfill."
    if tier == "Medium":
        if status == "No_Record":
            return "Send a reminder now and record it (none sent yet)."
        return "Phone call (SMS did not reach the patient)." if unreachable else "Send a second reminder 24 hours before."
    return "Send a standard reminder and record it." if status == "No_Record" else "No extra action."


def predict(a):
    X = make_X(to_frame(a))
    p = float(MODEL.predict_proba(X)[0])
    tier = str(MODEL.tier([p])[0])
    return {"p": p, "tier": tier, "action": action(tier, a["sms_status"]), "note": sms_note(a["sms_status"]),
            "drivers": drivers(a, X, p)}


# charts
UNITS = {"pct": lambda v: f"{v * 100:.0f}%", "pct1": lambda v: f"{v * 100:.1f}%", "min": lambda v: f"{v:.0f} min",
         "hours": lambda v: f"{v:.1f} h", "hours2": lambda v: f"{v:.2f} h", "num": lambda v: f"{v:.1f}",
         "count": lambda v: f"{v:,.0f}", "imp": lambda v: f"{v:.3f}"}


def fmt(unit, v):
    return UNITS.get(unit, lambda x: f"{x:,.2f}")(float(v))


def pretty(label):
    return CLINIC_NAME.get(label) or str(label).replace("_", " ")


def draw(fig, height):
    fig.update_layout(height=height, margin=dict(l=0, r=40, t=10, b=0), legend_title_text="")
    st.plotly_chart(fig, config={"displayModeBar": False})


def bars(title, items, unit="num", series=None, highlight=False):
    """Horizontal bars. items = [[label, value]]; for grouped bars value is a list, one entry per series name."""
    st.markdown(f"**{title}**")
    if not items:
        st.caption("No data available.")
        return
    if series:
        rows = [(pretty(i[0]), s, v) for i in items for s, v in zip(series, i[1])]
        df = pd.DataFrame(rows, columns=["label", "series", "value"])
        df["text"] = df["value"].map(lambda v: fmt(unit, v))
        fig = px.bar(df, x="value", y="label", color="series", barmode="group", orientation="h", text="text",
                     color_discrete_sequence=[TEAL, AMBER])
        height = 60 + 30 * len(df)
    else:
        df = pd.DataFrame({"label": [pretty(i[0]) for i in items], "value": [i[1] for i in items]})
        df["text"] = df["value"].map(lambda v: fmt(unit, v))
        # a bar "stands out" when it is at least 15% above the average bar of its chart
        df["stands out"] = ["yes" if highlight and len(df) > 1 and v >= 1.15 * df["value"].mean() else "no" for v in df["value"]]
        fig = px.bar(df, x="value", y="label", orientation="h", text="text", color="stands out",
                     color_discrete_map={"no": TEAL, "yes": CORAL})
        fig.update_layout(showlegend=False)
        height = 50 + 32 * len(df)
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(autorange="reversed", title=None)
    draw(fig, height)


def line(title, x, series, unit):
    st.markdown(f"**{title}**")
    df = pd.DataFrame([(xi, s["name"], v) for s in series for xi, v in zip(x, s["values"])],
                      columns=["x", "series", "value"])
    fig = px.line(df, x="x", y="value", color="series", markers=True, color_discrete_sequence=[TEAL, AMBER])
    fig.update_xaxes(title=None)
    fig.update_yaxes(title=None)
    draw(fig, 300)


def chart(c):
    unit = c.get("unit", "num")
    if c.get("type") == "line":
        line(c["title"], c["x"], c["series"], unit)
    elif c.get("type") == "grouped":
        bars(c["title"], c["items"], unit, c["series"])
    else:
        bars(c["title"], c["items"], unit, highlight=True)


def cards(pairs):
    """Big numbers with a caption, in even rows (3 per row for 6 or 9 cards, 4 + 3 for 7). pairs = [(value, caption)]."""
    rows = -(-len(pairs) // 4)
    per_row = -(-len(pairs) // rows)
    for start in range(0, len(pairs), per_row):
        for col, (value, caption) in zip(st.columns(per_row), pairs[start:start + per_row]):
            col.markdown(f"## {value}")
            col.caption(caption)


def two_columns(charts):
    for start in range(0, len(charts), 2):
        for col, c in zip(st.columns(2), charts[start:start + 2]):
            with col:
                c()


# page
st.title("HOPES Triage")
st.caption("Healthcare Outpatient Prediction & Evaluation Support · Decision support only. "
           "This app does not save what you enter.")
tab_overview, tab_triage = st.tabs(["Overview", "Triage"])

with tab_overview:
    if OVERVIEW and OVERVIEW.get("sections"):
        cards([(fmt(s["unit"], s["value"]), s["label"]) for s in OVERVIEW["stats"]])
        st.caption("Orange-red bars stand out: they are at least 15% above the average of the bars in that chart.")
        for sec in OVERVIEW["sections"]:
            st.markdown(f"### {sec['title']}")
            if sec.get("takeaway"):
                st.markdown(f"**Takeaway:** {sec['takeaway']}")
            if sec.get("note"):
                st.caption(sec["note"])
            two_columns([lambda c=c: chart(c) for c in sec["charts"]])
    else:
        st.info("Overview data has not been generated yet. Run `python src/make_overview.py`.")

    if METRICS and SUMMARY:
        st.markdown("### Risk model summary")
        st.caption("How well the model ranks appointments, and what it relies on. Test period only. "
                   "These figures describe ranking quality, not certainty for an individual patient.")
        t = METRICS["test"]["gradient_boosting_calibrated"]
        cards([(f"{t['roc_auc']:.2f}", "ranking score (0.5 = chance)"),
               (f"{t['top10']['recall'] * 100:.0f}%", "of no-shows caught in the top 10% of risk"),
               (f"{t['top10']['lift']:.1f}x", "better than picking at random")])
        by_day = sorted(SUMMARY.get("by_weekday", []), key=lambda r: WEEKDAYS.index(r["scheduled_weekday"]))
        q = SUMMARY.get("sms_data_quality", {})
        two_columns([
            lambda: bars("Appointments by risk tier", [[k, SUMMARY["tier_counts"].get(k, 0)] for k in TIER_COLOR], "count"),
            lambda: bars("Share of appointments in the High tier, by weekday",
                         [[r["scheduled_weekday"], r["high"] / r["appointments"]] for r in by_day], "pct1"),
            lambda: bars("What the model relies on",
                         [[x["feature"], x["importance"]] for x in SUMMARY.get("feature_importance", [])], "imp"),
            lambda: bars("Appointments with an SMS reminder record, by clinic",
                         [[r["clinic_code"], r["share_with_sms_record"]] for r in q.get("by_clinic", [])], "pct"),
            lambda: bars("No-show rate by reminder lead time (hours before)",
                         [[f"{r['sms_lead_time_hours']:g} h", r["no_show_rate"]] for r in q.get("by_lead_time", [])], "pct1"),
            lambda: bars("Reminder delivery outcomes", list(q.get("delivery_states", {}).items()), "count")])

with tab_triage:
    st.markdown("### Appointment risk check")
    st.caption("No patient name or ID is needed. Use representative, non-identifying details.")
    left, right = st.columns([1.1, 1])
    with left:
        with st.form("triage"):
            clinic = st.selectbox("Clinic", sorted(CLINICS), format_func=lambda c: CLINIC_NAME[c], key="clinic")
            c1, c2 = st.columns(2)
            specialty = c1.selectbox("Specialty", OPTIONS["specialty"], key="specialty")
            channel = c2.selectbox("Booked through", [b for b in OPTIONS["booking_channel"] if b != "Walk_In"],
                                   format_func=pretty, key="channel")
            insurance = st.selectbox("Insurance plan", OPTIONS["insurance_plan"], format_func=pretty, key="insurance")
            c3, c4 = st.columns(2)
            distance = c3.number_input("Distance to clinic (km)", min_value=0.0, max_value=500.0, value=None,
                                       step=0.5, placeholder="e.g. 8.5", key="distance")
            hour = c4.selectbox("Appointment hour", list(range(7, 19)), format_func=lambda h: f"{h:02d}:00", key="hour")
            weekday = st.selectbox("Day of the week", [d for d in WEEKDAYS if d in OPTIONS["weekday"]], key="weekday")
            sms = st.selectbox("Reminder record", list(SMS_LABELS), format_func=SMS_LABELS.get, key="sms",
                               help="Choose “Not sent” if no reminder has been sent.")
            c5, c6 = st.columns(2)
            visits = c5.number_input("Earlier visits (optional)", min_value=0, max_value=500, value=None, step=1, key="visits")
            shows = c6.number_input("Earlier no-shows (optional)", min_value=0, max_value=500, value=None, step=1, key="shows")
            submitted = st.form_submit_button("Check risk")

    with right:
        if not submitted:
            st.info("Fill in the form and choose “Check risk” to see the risk tier and the suggested action.")
        elif distance is None:
            st.error("Enter the distance to the clinic.")
        elif shows is not None and (visits is None or shows > visits):
            st.error("Earlier no-shows cannot be larger than earlier visits, and they need earlier visits.")
        else:
            r = predict({"clinic_code": clinic, "specialty": specialty, "booking_channel": channel,
                         "insurance_plan": insurance, "distance_km": float(distance), "scheduled_weekday": weekday,
                         "scheduled_hour": int(hour), "sms_status": sms,
                         "prior_visits": None if visits is None else int(visits),
                         "prior_no_shows": None if shows is None else int(shows)})
            with st.container(border=True):
                st.markdown(f"## :{TIER_COLOR[r['tier']]}[{r['tier']} risk]")
                st.markdown(f"Estimated chance of a no-show: **{r['p'] * 100:.0f}%**")
                st.progress(min(max(r["p"], 0.0), 1.0))
                st.markdown("**Suggested action**")
                st.write(r["action"])
                if r["note"]:
                    st.markdown("**Reminder record**")
                    st.write(r["note"])
                if r["drivers"]:
                    st.markdown("**What raises this risk**")
                    for d in r["drivers"]:
                        st.markdown(f"- {d['factor']}: {d['value']} (+{d['points']} points)")
                st.caption("Decision support only. The model ranks risk modestly better than chance.")