import json
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.config import DATA_PROCESSED as P, ROOT

OUT = ROOT / "app" / "artifacts" / "overview.json"
MIN_CELL = 30
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SHIFTS = {"Morning_07_13": "Morning (07-13)", "Afternoon_13_19": "Afternoon (13-19)"}
SERIES = ["Typical", "Slowest 10%"]
COLS = ["booking_channel", "insurance_plan", "clinic_code", "branch_tier", "scheduled_weekday", "scheduled_hour",
        "shift_window", "distance_km", "is_no_show", "is_left_without_seen", "is_wait_time_invalid", "wait_minutes",
        "kiosk_event_count", "kiosk_queue_threshold_breach", "kiosk_max_queue_depth_at_checkin",
        "has_lab", "lab_turnaround_hours", "lab_panel_type", "lab_analyzer_downtime"]


def p90(x):
    return x.quantile(0.90)


def label(key, names=None):
    parts = key if isinstance(key, tuple) else (key,)
    return " · ".join((names or {}).get(p, str(p)) for p in parts)


def bars(d, by, value, how, title, unit, order=None, names=None):
    """Single-series bars: [label, value] per group; groups with fewer than MIN_CELL values are hidden."""
    g = d.groupby(by, observed=True)[value].agg(["count", how])
    g = g[g["count"] >= MIN_CELL]
    if order:
        g = g.reindex([o for o in order if o in g.index])
    return {"type": "bars", "title": title, "unit": unit,
            "items": [[label(k, names), float(v)] for k, v in g[how].items()]}


def grouped(d, by, value, title, unit, names=None):
    """Two bars per group: typical (median) and slowest 10% (90th percentile)."""
    g = d.groupby(by, observed=True)[value].agg(["count", "median", p90])
    g = g[g["count"] >= MIN_CELL]
    return {"type": "grouped", "title": title, "unit": unit, "series": SERIES,
            "items": [[label(k, names), [float(r["median"]), float(r["p90"])]] for k, r in g.iterrows()]}


def hourly(valid):
    g = valid.groupby("scheduled_hour")["wait_minutes"].agg(["count", "median", p90])
    g = g[g["count"] >= MIN_CELL]
    return {"type": "line", "title": "Wait before consultation by scheduled hour (minutes)", "unit": "min",
            "x": [f"{int(h):02d}:00" for h in g.index],
            "series": [{"name": SERIES[0], "values": [float(v) for v in g["median"]]},
                       {"name": SERIES[1], "values": [float(v) for v in g["p90"]]}]}


def main():
    d = pd.read_parquet(P / "analysis_dataset.parquet", columns=COLS)
    booked = d[d["booking_channel"].astype(str) != "Walk_In"].copy()
    booked["is_no_show"] = booked["is_no_show"].astype(int)
    dist = pd.to_numeric(booked["distance_km"], errors="coerce")
    booked["distance_band"] = pd.cut(dist, [-0.01, 5, 10, 15, 20, 30, 1e9],
                                     labels=["0-5 km", "5-10 km", "10-15 km", "15-20 km", "20-30 km", "30+ km"])
    valid = d[d["is_wait_time_invalid"] == False]  # noqa: E712  (invalid waits excluded, as in the decision log)
    valid = valid.assign(is_lwbs=valid["is_left_without_seen"].astype(float))
    labs = d[d["has_lab"] == True].copy()  # noqa: E712
    labs["downtime"] = labs["lab_analyzer_downtime"].astype("float")
    kiosk = d[d["kiosk_event_count"].notna()].copy()
    kiosk["breach"] = kiosk["kiosk_queue_threshold_breach"].eq(True).astype(int)
    n_neg = int((labs["lab_turnaround_hours"] < 0).sum())
    labs = labs[labs["lab_turnaround_hours"] >= 0].copy()   # result before sample = data error, excluded
    labs["lab_turnaround_min"] = labs["lab_turnaround_hours"] * 60
    coverage = len(kiosk) / len(d) * 100

    # ---- one-line takeaways, computed from the same data (so they never go stale)
    rate = booked["is_no_show"].mean()
    far, near = (booked.loc[m, "is_no_show"].mean() for m in (dist > 15, dist <= 15))
    cc = booked.loc[booked["booking_channel"] == "Call_Center", "is_no_show"].mean()
    sp = booked.loc[booked["insurance_plan"] == "Self_Pay_Cash", "is_no_show"].mean()
    take_ns = (f"About {rate:.0%} of booked appointments are no-shows, but {far:.0%} beyond 15 km (against {near:.0%} within it), "
               f"{cc:.0%} for call-center bookings and {sp:.0%} for self-pay patients.")
    g = valid.groupby(["branch_tier", "shift_window"], observed=True).agg(
        n=("wait_minutes", "count"), med=("wait_minutes", "median"), lwbs=("is_lwbs", "mean"))
    g = g[g["n"] >= MIN_CELL]
    top = g["med"].idxmax()
    top_name = label(top, SHIFTS).replace("_", " ")
    rest = g.drop(top)["med"].median()
    take_wait = (f"The typical wait is {valid['wait_minutes'].median():.0f} min, but {top_name} is slowest at "
                 f"{g.loc[top, 'med']:.0f} min (about {rest:.0f} min elsewhere)"
                 + (f" and has the most walkouts ({g.loc[top, 'lwbs']:.1%})." if g["lwbs"].idxmax() == top else "."))
    take_cong = (f"About {kiosk['breach'].mean():.0%} of kiosk check-ins hit a queue breach. "
                 f"Kiosk data covers only {coverage:.0f}% of appointments, so treat this as a guide.")
    normal = labs.loc[labs["downtime"] == 0, "lab_turnaround_min"].median()
    down = labs.loc[labs["downtime"] == 1, "lab_turnaround_min"].median()
    take_lab = (f"A typical lab result takes {labs['lab_turnaround_min'].median():.0f} min, but {down:.0f} min during "
                f"analyzer downtime ({down / normal:.1f} times longer than the {normal:.0f} min in normal operation)."
                if pd.notna(down) and pd.notna(normal) and normal > 0 else
                f"A typical lab result takes {labs['lab_turnaround_min'].median():.0f} min.")

    stats = [
        {"value": float(rate), "unit": "pct1", "label": "no-show rate (booked appointments)"},
        {"value": float(valid["wait_minutes"].median()), "unit": "min", "label": "typical wait before consultation"},
        {"value": float(p90(valid["wait_minutes"])), "unit": "min", "label": "9 in 10 patients wait less than this"},
        {"value": float(valid["is_lwbs"].mean()), "unit": "pct1", "label": "walkout rate (left without being seen)"},
        {"value": float(kiosk["breach"].mean()), "unit": "pct1", "label": "kiosk check-ins hitting a queue breach"},
        {"value": float(labs["lab_turnaround_min"].median()), "unit": "min",
         "label": f"typical lab result time (about {labs['lab_turnaround_hours'].median():.1f} h)"},
        {"value": float(p90(labs["lab_turnaround_min"])), "unit": "min",
         "label": f"9 in 10 lab results are back within this (about {p90(labs['lab_turnaround_hours']):.1f} h)"}]

    sections = [
        {"title": "No-shows", "takeaway": take_ns, "note": "Booked appointments only (walk-ins excluded).", "charts": [
            bars(booked, "distance_band", "is_no_show", "mean", "No-show rate by distance to clinic", "pct1"),
            bars(booked, "booking_channel", "is_no_show", "mean", "No-show rate by booking channel", "pct1"),
            bars(booked, "insurance_plan", "is_no_show", "mean", "No-show rate by insurance plan", "pct1"),
            bars(booked, "scheduled_weekday", "is_no_show", "mean", "No-show rate by weekday", "pct1", DAYS)]},
        {"title": "Waits and walkouts", "takeaway": take_wait,
         "note": "Time from check-in to the start of the consultation (invalid times excluded). Typical is the middle patient; "
                 "slowest 10% is the wait that 9 in 10 patients beat. Walkout rate is the share of all appointments, "
                 "including no-shows, where the patient left without being seen.",
         "charts": [
            bars(valid, "clinic_code", "wait_minutes", "median", "Typical wait by clinic (minutes)", "min"),
            grouped(valid, ["branch_tier", "shift_window"], "wait_minutes", "Wait before consultation by branch tier and shift (minutes)", "min", SHIFTS),
            bars(valid, ["branch_tier", "shift_window"], "is_lwbs", "mean", "Walkout rate by branch tier and shift", "pct1", names=SHIFTS),
            hourly(valid)]},
        {"title": "Congestion", "takeaway": take_cong, "note": f"Kiosk data covers {coverage:.0f}% of appointments.", "charts": [
            bars(kiosk, "clinic_code", "breach", "mean", "Share of check-ins with a queue-threshold breach", "pct1"),
            bars(kiosk, "clinic_code", "kiosk_max_queue_depth_at_checkin", "mean", "Average queue depth at check-in", "num")]},
        {"title": "Lab results", "takeaway": take_lab,
         "note": "Minutes from sample collection to result. Orders with a result time before the sample time (data errors) are excluded"
                 + (f" ({n_neg:,} orders)." if n_neg else " (none found)."),
         "charts": [
            bars(labs, "lab_panel_type", "lab_turnaround_min", "median", "Typical lab result time by test panel (minutes)", "min"),
            grouped(labs, "downtime", "lab_turnaround_min", "Lab result time: normal operation vs analyzer downtime (minutes)", "min",
                    names={0.0: "Normal operation", 1.0: "Analyzer downtime"})]}]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"stats": stats, "sections": sections}, indent=2), encoding="utf-8")
    print(f"Written: {OUT}")


if __name__ == "__main__":
    main()