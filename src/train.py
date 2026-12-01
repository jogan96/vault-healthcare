import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd 
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

sys.path.append(str(Path(__file__).resolve().parents[1]))
from src.config import DATA_PROCESSED as P, ROOT
from src.features import (AUDIT_COLUMNS, CATEGORICAL, NUMERIC, TARGET, RiskModel, add_patient_history,
                          add_sms_status, feature_columns, make_X)

ARTIFACTS = ROOT / "app" / "artifacts"
OUT = ROOT / "docs" / "model_report.md"
# Only these columns are read from the 65-column dataset (saves memory on 2 million rows)
READ_COLUMNS = sorted(set(
    ["appointment_id", "patient_id", "scheduled_local", "scheduled_month", TARGET, "has_sms",
     "sms_delivery_state", "sms_patient_response", "sms_lead_time_hours"]
    + CATEGORICAL + AUDIT_COLUMNS + [c for c in NUMERIC if not c.startswith("prior_")]))
MIN_CELL = 20          # groups smaller than this are never reported
HIGH_SHARE = 0.10      # High tier = top 10% of risk scores
MEDIUM_SHARE = 0.30    # Medium tier = next 20% (top 30% overall)


def split_by_time(df):
    """Train on the earliest 60% of the timeline, validate on the next 20%, test on the last 20%."""
    t = df["scheduled_local"]
    q60, q80 = t.quantile([0.6, 0.8])
    return df[t <= q60], df[(t > q60) & (t <= q80)], df[t > q80]


def build_logreg(cat, num):
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
        ("num", Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                          ("sc", StandardScaler())]), num)])
    return Pipeline([("pre", pre), ("model", LogisticRegression(max_iter=1000))])


def build_hgb(cat, num):
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan,
                         encoded_missing_value=np.nan)
    pre = ColumnTransformer([("cat", enc, cat), ("num", "passthrough", num)])
    model = HistGradientBoostingClassifier(
        categorical_features=[True] * len(cat) + [False] * len(num),
        learning_rate=0.06, max_iter=300, early_stopping=True, random_state=42)
    return Pipeline([("pre", pre), ("model", model)])


def topk(y, p, fractions=(0.1, 0.2)):
    """Precision, recall and lift if staff act on the highest-risk share of appointments."""
    order = np.argsort(-p, kind="stable")
    base = y.mean()
    out = {}
    for f in fractions:
        k = max(1, int(len(y) * f))
        hit = y[order[:k]]
        out[f"top{int(f * 100)}"] = {
            "precision": float(hit.mean()),
            "recall": float(hit.sum() / max(y.sum(), 1)),
            "lift": float(hit.mean() / base) if base > 0 else None}
    return out


def evaluate(y, p):
    return {"roc_auc": float(roc_auc_score(y, p)), "pr_auc": float(average_precision_score(y, p)),
            "brier": float(brier_score_loss(y, p)), "base_rate": float(y.mean()), **topk(y, p)}


def group_breakdown(test, p):
    """Does the model work about as well for every group? Aggregates only."""
    t = test.assign(risk=p, age_group=pd.cut(
        pd.to_numeric(test["age_at_visit"], errors="coerce"), [-1, 17, 34, 49, 64, 200],
        labels=["0-17", "18-34", "35-49", "50-64", "65+"]))
    out = {}
    for col in ["gender", "insurance_plan", "branch_tier", "age_group"]:
        rows = []
        for g, d in t.groupby(col, observed=True):
            if len(d) < MIN_CELL:
                continue
            y = d[TARGET].to_numpy()
            auc = roc_auc_score(y, d["risk"]) if 0 < y.sum() < len(y) else None
            rows.append({"group": str(g), "appointments": int(len(d)), "no_show_rate": float(y.mean()),
                         "avg_risk": float(d["risk"].mean()), "auc": None if auc is None else float(auc)})
        out[col] = rows
    return out


def make_summary(df, test, p_test, tiers, importance):
    """Aggregates for the dashboard. Nothing below MIN_CELL, no patient-level rows."""
    t = test.assign(risk=p_test, tier=tiers)
    t["is_high"] = t["tier"].eq("High")
    t["is_medium"] = t["tier"].eq("Medium")
    out = {"min_cell_size": MIN_CELL, "test_appointments": int(len(t)),
           "tier_counts": {k: int(v) for k, v in t["tier"].value_counts().items()}}
    for key, col in [("by_weekday", "scheduled_weekday"), ("by_clinic", "clinic_code"),
                     ("by_specialty", "specialty")]:
        g = t.groupby(col, observed=True).agg(
            appointments=("tier", "size"), high=("is_high", "sum"), medium=("is_medium", "sum"),
            avg_risk=("risk", "mean"), no_show_rate=(TARGET, "mean")).reset_index()
        out[key] = g[g["appointments"] >= MIN_CELL].round(4).to_dict("records")
    out["feature_importance"] = importance

    # SMS documentation quality, on all appointments
    has = df["has_sms"].eq(True)
    q = df.assign(has_sms_record=has)
    by_clinic = q.groupby("clinic_code", observed=True).agg(
        appointments=("has_sms_record", "size"), share_with_sms_record=("has_sms_record", "mean")).reset_index()
    by_month = q.groupby("scheduled_month", observed=True).agg(
        appointments=("has_sms_record", "size"), share_with_sms_record=("has_sms_record", "mean")).reset_index()
    status = df.groupby("sms_status").agg(
        appointments=(TARGET, "size"), no_show_rate=(TARGET, "mean")).reset_index()
    delivered = df[has & df["sms_delivery_state"].astype("string").str.upper().eq("DELIVERED")]
    out["sms_data_quality"] = {
        "share_with_sms_record": float(has.mean()),
        "by_clinic": by_clinic[by_clinic["appointments"] >= MIN_CELL].round(4).to_dict("records"),
        "by_month": by_month[by_month["appointments"] >= MIN_CELL].round(4).to_dict("records"),
        "by_lead_time": (df[has].groupby("sms_lead_time_hours").agg(
            appointments=(TARGET, "size"), no_show_rate=(TARGET, "mean")).reset_index()
            .query("appointments >= @MIN_CELL").round(4).to_dict("records")),
        "delivery_states": {str(k): int(v) for k, v in df.loc[has, "sms_delivery_state"].value_counts().items()},
        "delivered_without_response_share": float(delivered["sms_patient_response"].isna().mean()) if len(delivered) else None,
        "by_sms_status": status[status["appointments"] >= MIN_CELL].round(4).to_dict("records")}
    return out


def make_options(df, X):
    """Dropdown values and typical values for the app. Categories only, no patient rows."""
    clinics = (df[["clinic_code", "city", "branch_tier", "consultation_rooms"]]
               .astype({"clinic_code": str, "city": str, "branch_tier": str})
               .drop_duplicates("clinic_code").sort_values("clinic_code"))
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    uniq = lambda c: sorted(df[c].astype(str).unique())
    return {"clinics": clinics.to_dict("records"), "specialty": uniq("specialty"),
            "booking_channel": uniq("booking_channel"), "insurance_plan": uniq("insurance_plan"),
            "weekday": [d for d in days if d in set(df["scheduled_weekday"])],
            "baseline": {c: (X[c].mode(dropna=True).iloc[0] if c in CATEGORICAL else float(X[c].median()))
                         for c in X.columns}}


def write_report(results, args, sizes, thresholds):
    r = ["# Model report", "", "Generated by `python src/train.py`. Metrics only, no patient-level rows.", "",
         f"- SMS features in the model: {'yes' if args.with_sms else 'no'}",
         f"- Rows: train {sizes[0]:,} / validation {sizes[1]:,} / test {sizes[2]:,} (split by scheduled date)",
         f"- No-show rate in test: {results['logistic_regression']['base_rate'] * 100:.1f}%",
         f"- Tier thresholds (calibrated probability): High >= {thresholds['high']:.3f}, Medium >= {thresholds['medium']:.3f}", "",
         "| Model | ROC-AUC | PR-AUC | Brier | Top 10% recall | Top 10% lift | Top 20% recall | Top 20% lift |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, m in results.items():
        r.append(f"| {name} | {m['roc_auc']:.3f} | {m['pr_auc']:.3f} | {m['brier']:.3f} | "
                 f"{m['top10']['recall'] * 100:.1f}% | {m['top10']['lift']:.2f} | "
                 f"{m['top20']['recall'] * 100:.1f}% | {m['top20']['lift']:.2f} |")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(r), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-sms", action="store_true", help="include SMS features in the model")
    args = ap.parse_args()

    df = pd.read_parquet(P / "analysis_dataset.parquet", columns=READ_COLUMNS)
    # Booked appointments only: a walk-in has no booking, so it cannot be a no-show
    df = df[df["scheduled_local"].notna() & df["booking_channel"].astype(str).ne("Walk_In")].copy()
    df[TARGET] = df[TARGET].astype(int)      # Left_Without_Seen is already 0 (not a no-show)
    df = add_sms_status(df)
    df = add_patient_history(df)

    print("\nLeakage check: no-show rate by sms_status (review before using --with-sms)")
    print(df.groupby("sms_status")[TARGET].agg(appointments="size", no_show_rate="mean").round(3))

    cat, num = feature_columns(args.with_sms)
    train, val, test = split_by_time(df)
    Xtr, Xva, Xte = (make_X(d, args.with_sms) for d in (train, val, test))
    ytr, yva, yte = (d[TARGET].to_numpy() for d in (train, val, test))
    print(f"\nRows: train {len(train):,} / val {len(val):,} / test {len(test):,}; no-show rate train {ytr.mean():.3f}")

    results = {}
    sub = np.random.RandomState(42).choice(len(Xtr), min(len(Xtr), 300_000), replace=False)
    lr = build_logreg(cat, num).fit(Xtr.iloc[sub], ytr[sub])   # sampled for speed
    results["logistic_regression"] = evaluate(yte, lr.predict_proba(Xte)[:, 1])

    hgb = build_hgb(cat, num).fit(Xtr, ytr)
    raw_val = hgb.predict_proba(Xva)[:, 1]
    results["gradient_boosting_uncalibrated"] = evaluate(yte, hgb.predict_proba(Xte)[:, 1])

    cal = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(raw_val, yva)
    cal_val = cal.predict(raw_val)
    thresholds = {"high": float(np.quantile(cal_val, 1 - HIGH_SHARE)),
                  "medium": float(np.quantile(cal_val, 1 - MEDIUM_SHARE))}
    model = RiskModel(hgb, cal, thresholds, cat, num)
    p_test = model.predict_proba(Xte)
    results["gradient_boosting_calibrated"] = evaluate(yte, p_test)

    best = results["gradient_boosting_calibrated"]["roc_auc"]
    if best > 0.9:
        print(f"\nWARNING: test ROC-AUC {best:.3f} is very high. Check for a leaked column.")

    idx = np.random.RandomState(42).choice(len(Xva), min(5000, len(Xva)), replace=False)
    pi = permutation_importance(hgb, Xva.iloc[idx], yva[idx], scoring="average_precision",
                                n_repeats=3, random_state=42)
    importance = sorted(({"feature": c, "importance": float(v)} for c, v in zip(Xva.columns, pi.importances_mean)),
                        key=lambda d: -d["importance"])[:10]

    metrics = {"with_sms": args.with_sms, "rows": {"train": len(train), "val": len(val), "test": len(test)},
               "test": results, "by_group": group_breakdown(test, p_test), "feature_importance": importance}
    summary = make_summary(df, test, p_test, model.tier(p_test), importance)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, ARTIFACTS / "model.joblib")
    options = make_options(df, Xtr)
    for name, obj in [("thresholds", thresholds), ("metrics", metrics), ("summary", summary), ("options", options)]:
        (ARTIFACTS / f"{name}.json").write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
    write_report(results, args, (len(train), len(val), len(test)), thresholds)

    print("\nTest results")
    for name, m in results.items():
        print(f"  {name}: ROC-AUC {m['roc_auc']:.3f}, PR-AUC {m['pr_auc']:.3f} (base rate {m['base_rate']:.3f}), "
              f"top-10% recall {m['top10']['recall']:.2f}")
    print(f"\nSaved to {ARTIFACTS}\nWritten: {OUT}")


if __name__ == "__main__":
    main()