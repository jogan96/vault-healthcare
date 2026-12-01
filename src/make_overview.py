import json
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.config import DATA_PROCESSED as P, ROOT

OUT = ROOT / "app" / "artifacts" / "overview.json"
MIN_CELL = 20
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
COLS = ["booking_channel", "insurance_plan", "clinic_code", "scheduled_weekday", "shift_window", "is_no_show",
        "wait_minutes", "kiosk_event_count", "kiosk_queue_threshold_breach", "kiosk_max_queue_depth_at_checkin",
        "has_lab", "lab_turnaround_hours", "lab_panel_type", "lab_analyzer_downtime"]


def chart(d, by, value, how, title, unit, order=None, names=None):
    """[label, value] per group (groups with fewer than MIN_CELL values hidden)."""
    g = d.groupby(by, observed=True)[value].agg(["count", how])
    g = g[g["count"] >= MIN_CELL]
    if order:
        g = g.reindex([o for o in order if o in g.index])
    items = [[(names or {}).get(k, str(k)), float(v)] for k, v in g[how].items()]
    return {"title": title, "unit": unit, "items": items}


def main():
    d = pd.read_parquet(P / "analysis_dataset.parquet", columns=COLS)
    booked = d[d["booking_channel"].astype(str) != "Walk_In"].copy()
    booked["is_no_show"] = booked["is_no_show"].astype(int)
    kiosk = d[d["kiosk_event_count"].notna()].copy()
    kiosk["breach"] = kiosk["kiosk_queue_threshold_breach"].eq(True).astype(int)
    lab = d[d["has_lab"].eq(True) & (d["lab_turnaround_hours"] >= 0)].copy()
    lab["downtime"] = lab["lab_analyzer_downtime"].astype("float")

    sections = [
        {"title": "No-shows", "note": "Booked appointments only (walk-ins excluded).", "charts": [
            chart(booked, "booking_channel", "is_no_show", "mean", "No-show rate by booking channel", "pct"),
            chart(booked, "insurance_plan", "is_no_show", "mean", "No-show rate by insurance plan", "pct"),
            chart(booked, "scheduled_weekday", "is_no_show", "mean", "No-show rate by weekday", "pct", DAYS)]},
        {"title": "Waits", "note": "Time from check-in to consultation start. Visits with invalid times are excluded.", "charts": [
            chart(d, "clinic_code", "wait_minutes", "median", "Median wait by clinic", "min"),
            chart(d, "shift_window", "wait_minutes", "median", "Median wait by shift", "min")]},
        {"title": "Congestion", "note": f"Kiosk data covers {len(kiosk) / len(d) * 100:.0f}% of appointments.", "charts": [
            chart(kiosk, "clinic_code", "breach", "mean", "Share of check-ins with a queue-threshold breach", "pct"),
            chart(kiosk, "clinic_code", "kiosk_max_queue_depth_at_checkin", "mean", "Average queue depth at check-in", "num")]},
        {"title": "Lab turnaround", "note": "Hours from sample collection to result. Orders with negative times excluded.", "charts": [
            chart(lab, "lab_panel_type", "lab_turnaround_hours", "median", "Median turnaround by test panel", "hours"),
            chart(lab, "downtime", "lab_turnaround_hours", "median", "Median turnaround and analyzer downtime", "hours",
                  names={0.0: "No downtime", 1.0: "Downtime"})]}]
    stats = [
        {"value": float(booked["is_no_show"].mean()), "unit": "pct", "label": "of booked appointments are no-shows"},
        {"value": float(d["wait_minutes"].median()), "unit": "min", "label": "median wait before consultation"},
        {"value": float(kiosk["breach"].mean()), "unit": "pct", "label": "of kiosk check-ins hit a queue breach"},
        {"value": float(lab["lab_turnaround_hours"].median()), "unit": "hours", "label": "median lab turnaround"}]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"stats": stats, "sections": sections}, indent=2), encoding="utf-8")
    print(f"Written: {OUT}")


if __name__ == "__main__":
    main()