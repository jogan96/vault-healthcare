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
    """Two bars per group: median and 90th percentile."""
    g = d.groupby(by, observed=True)[value].agg(["count", "median", p90])
    g = g[g["count"] >= MIN_CELL]
    return {"type": "grouped", "title": title, "unit": unit, "series": ["Median", "P90"],
            "items": [[label(k, names), [float(r["median"]), float(r["p90"])]] for k, r in g.iterrows()]}


def hourly(valid):
    g = valid.groupby("scheduled_hour")["wait_minutes"].agg(["count", "median", p90])
    g = g[g["count"] >= MIN_CELL]
    return {"type": "line", "title": "Wait by scheduled hour (minutes)", "unit": "min",
            "x": [f"{int(h):02d}:00" for h in g.index],
            "series": [{"name": "Median", "values": [float(v) for v in g["median"]]},
                       {"name": "P90", "values": [float(v) for v in g["p90"]]}]}


def main():
    d = pd.read_parquet(P / "analysis_dataset.parquet", columns=COLS)
    booked = d[d["booking_channel"].astype(str) != "Walk_In"].copy()
    booked["is_no_show"] = booked["is_no_show"].astype(int)
    booked["distance_band"] = pd.cut(pd.to_numeric(booked["distance_km"], errors="coerce"),
                                     [-0.01, 5, 10, 15, 20, 30, 1e9],
                                     labels=["0-5 km", "5-10 km", "10-15 km", "15-20 km", "20-30 km", "30+ km"])
    valid = d[d["is_wait_time_invalid"] == False]  # noqa: E712  (invalid waits excluded, as in the decision log)
    valid = valid.assign(is_lwbs=valid["is_left_without_seen"].astype(float))
    labs = d[d["has_lab"] == True].copy()  # noqa: E712
    labs["downtime"] = labs["lab_analyzer_downtime"].astype("float")
    kiosk = d[d["kiosk_event_count"].notna()].copy()
    kiosk["breach"] = kiosk["kiosk_queue_threshold_breach"].eq(True).astype(int)
    n_neg = int((labs["lab_turnaround_hours"] < 0).sum())

    stats = [
        {"value": float(booked["is_no_show"].mean()), "unit": "pct1", "label": "of booked appointments are no-shows"},
        {"value": float(valid["wait_minutes"].median()), "unit": "min", "label": "median wait before consultation"},
        {"value": float(p90(valid["wait_minutes"])), "unit": "min", "label": "P90 wait (9 in 10 wait less than this)"},
        {"value": float(valid["is_lwbs"].mean()), "unit": "pct1", "label": "of appointments end in a walkout (left without being seen)"},
        {"value": float(labs["lab_turnaround_hours"].median()), "unit": "hours2", "label": "median lab turnaround"},
        {"value": float(p90(labs["lab_turnaround_hours"])), "unit": "hours2", "label": "P90 lab turnaround"}]

    sections = [
        {"title": "No-shows", "note": "Booked appointments only (walk-ins excluded).", "charts": [
            bars(booked, "distance_band", "is_no_show", "mean", "No-show rate by distance to clinic", "pct1"),
            bars(booked, "booking_channel", "is_no_show", "mean", "No-show rate by booking channel", "pct1"),
            bars(booked, "insurance_plan", "is_no_show", "mean", "No-show rate by insurance plan", "pct1"),
            bars(booked, "scheduled_weekday", "is_no_show", "mean", "No-show rate by weekday", "pct1", DAYS)]},
        {"title": "Waits and walkouts",
         "note": "Check-in to consultation start, visits with invalid times excluded. P90 means 9 in 10 patients wait less. "
                 "Walkout rate is the share of all appointments, including no-shows, that ended with the patient leaving without being seen.",
         "charts": [
            grouped(valid, ["branch_tier", "shift_window"], "wait_minutes", "Wait by branch tier and shift (minutes)", "min", SHIFTS),
            bars(valid, ["branch_tier", "shift_window"], "is_lwbs", "mean", "Walkout rate by branch tier and shift", "pct1", names=SHIFTS),
            hourly(valid)]},
        {"title": "Congestion", "note": f"Kiosk data covers {len(kiosk) / len(d) * 100:.0f}% of appointments.", "charts": [
            bars(kiosk, "clinic_code", "breach", "mean", "Share of check-ins with a queue-threshold breach", "pct1"),
            bars(kiosk, "clinic_code", "kiosk_max_queue_depth_at_checkin", "mean", "Average queue depth at check-in", "num")]},
        {"title": "Lab turnaround",
         "note": "Hours from sample collection to result, all lab orders" + (f" (includes {n_neg:,} orders with a result time before the sample time)." if n_neg else "."),
         "charts": [
            bars(labs, "lab_panel_type", "lab_turnaround_hours", "median", "Median turnaround by test panel", "hours"),
            grouped(labs, "downtime", "lab_turnaround_hours", "Turnaround: normal operation vs analyzer downtime (hours)", "hours2",
                    names={0.0: "Normal operation", 1.0: "Analyzer downtime"})]}]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"stats": stats, "sections": sections}, indent=2), encoding="utf-8")
    print(f"Written: {OUT}")


if __name__ == "__main__":
    main()