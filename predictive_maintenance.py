"""
predictive_maintenance.py
--------------------------
Machine failure prediction using RandomForestClassifier.
Trains on simulated sensor data (temperature, vibration, runtime, failures)
and predicts failure probability for each machine.
"""

import pandas as pd
import numpy as np
import os
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, roc_auc_score
import warnings
warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR  = os.path.join(BASE_DIR, "data")
MODEL_DIR = os.path.join(BASE_DIR, "models")
os.makedirs(MODEL_DIR, exist_ok=True)

SENSOR_FILE = os.path.join(DATA_DIR, "sensor_data.csv")
MODEL_FILE  = os.path.join(MODEL_DIR, "rf_maintenance.pkl")
SCALER_FILE = os.path.join(MODEL_DIR, "scaler.pkl")

# ── Machine metadata ───────────────────────────────────────────────────────────
MACHINES = {
    "M-101": "Welding Robot",
    "M-102": "Paint Booth",
    "M-103": "CNC Lathe",
    "M-104": "Hydraulic Press",
    "M-105": "Assembly Conveyor",
    "M-201": "Engine Test Bench",
    "M-202": "Gear Cutting Machine",
    "M-203": "Tyre Fitting Station",
    "M-204": "Frame Jig Welder",
    "M-205": "Final QC Station",
}

# Risk levels
def risk_label(prob: float) -> tuple:
    """Return (label, colour_css_class) based on probability."""
    if prob >= 0.70:
        return "CRITICAL",  "risk-critical"
    elif prob >= 0.45:
        return "HIGH",      "risk-high"
    elif prob >= 0.25:
        return "MODERATE",  "risk-moderate"
    else:
        return "LOW",       "risk-low"


# ══════════════════════════════════════════════════════════════════════════════
# 1. Generate Sensor Dataset
# ══════════════════════════════════════════════════════════════════════════════
def generate_sensor_data(seed: int = 42) -> pd.DataFrame:
    """
    Simulate 6 months of daily IoT sensor readings for each machine.
    Machines M-204 and M-102 are intentionally noisier / more failure-prone
    to match the downtime data patterns.
    """
    np.random.seed(seed)
    from datetime import date, timedelta

    start = date(2025, 1, 1)
    dates = [start + timedelta(days=i) for i in range(181)]

    # Machine-specific sensor baselines
    baselines = {
        "M-101": {"temp": 72,  "vib": 3.2, "runtime": 18, "fail_bias": 0.10},
        "M-102": {"temp": 85,  "vib": 4.8, "runtime": 20, "fail_bias": 0.22},
        "M-103": {"temp": 65,  "vib": 2.5, "runtime": 16, "fail_bias": 0.08},
        "M-104": {"temp": 78,  "vib": 5.1, "runtime": 19, "fail_bias": 0.12},
        "M-105": {"temp": 60,  "vib": 2.1, "runtime": 22, "fail_bias": 0.07},
        "M-201": {"temp": 88,  "vib": 3.9, "runtime": 18, "fail_bias": 0.14},
        "M-202": {"temp": 70,  "vib": 4.2, "runtime": 17, "fail_bias": 0.11},
        "M-203": {"temp": 62,  "vib": 2.8, "runtime": 15, "fail_bias": 0.09},
        "M-204": {"temp": 95,  "vib": 7.5, "runtime": 23, "fail_bias": 0.35},  # Most problematic
        "M-205": {"temp": 58,  "vib": 1.9, "runtime": 14, "fail_bias": 0.06},
    }

    rows = []
    cumulative_failures = {mid: 0 for mid in MACHINES}

    for d in dates:
        for mid, mname in MACHINES.items():
            b = baselines[mid]

            # Add gradual degradation over time (machines wear out)
            day_idx     = (d - start).days
            degradation = day_idx / 181 * 0.15      # 15% degradation over 6 months

            temperature = round(b["temp"] + degradation * 10 + np.random.normal(0, 3.5), 1)
            vibration   = round(b["vib"]  + degradation * 2  + np.random.normal(0, 0.8), 2)
            runtime_hrs = round(b["runtime"] + np.random.normal(0, 1.5), 1)
            prev_fails  = cumulative_failures[mid]

            # Failure probability: increases with temp, vibration, prev failures
            fail_prob = (
                b["fail_bias"]
                + (max(temperature - 80, 0) / 100)   # temp above 80°C raises risk
                + (max(vibration   - 4.0, 0) / 20)   # high vibration raises risk
                + (prev_fails * 0.03)                  # history of failures raises risk
                + degradation * 0.10
            )
            fail_prob = min(fail_prob, 0.95)
            failed = int(np.random.random() < fail_prob)

            if failed:
                cumulative_failures[mid] += 1

            rows.append({
                "date":               d.strftime("%Y-%m-%d"),
                "machine_id":         mid,
                "machine_name":       mname,
                "temperature_c":      temperature,
                "vibration_mms":      vibration,
                "runtime_hours":      runtime_hrs,
                "previous_failures":  prev_fails,
                "failure_occurred":   failed,          # Target variable (0/1)
            })

    df = pd.DataFrame(rows)
    df.to_csv(SENSOR_FILE, index=False)
    print(f"✅  sensor_data.csv  →  {len(df)} rows")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 2. Train RandomForest Model
# ══════════════════════════════════════════════════════════════════════════════
FEATURE_COLS = ["temperature_c", "vibration_mms", "runtime_hours", "previous_failures"]
TARGET_COL   = "failure_occurred"

def train_model(df: pd.DataFrame) -> dict:
    """
    Train a RandomForestClassifier on sensor data.
    Returns a dict with model, scaler, and evaluation metrics.
    """
    X = df[FEATURE_COLS]
    y = df[TARGET_COL]

    # ── Train/test split (80/20) ───────────────────────────────────────────
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # ── Feature scaling (important for probability calibration) ────────────
    scaler  = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    # ── Random Forest ─────────────────────────────────────────────────────
    rf_model = RandomForestClassifier(
        n_estimators = 150,
        max_depth    = 8,
        min_samples_leaf = 4,
        class_weight = "balanced",   # handle class imbalance
        random_state = 42,
        n_jobs       = -1,
    )
    rf_model.fit(X_train_s, y_train)

    # ── Evaluation ────────────────────────────────────────────────────────
    y_pred  = rf_model.predict(X_test_s)
    y_proba = rf_model.predict_proba(X_test_s)[:, 1]
    auc     = round(roc_auc_score(y_test, y_proba), 3)
    report  = classification_report(y_test, y_pred, output_dict=True)

    # ── Feature importance ────────────────────────────────────────────────
    feat_importance = dict(zip(FEATURE_COLS, rf_model.feature_importances_.round(4)))

    # ── Save model + scaler ───────────────────────────────────────────────
    joblib.dump(rf_model, MODEL_FILE)
    joblib.dump(scaler,   SCALER_FILE)

    print(f"✅  Model trained  |  AUC-ROC: {auc}  |  Accuracy: {round(report['accuracy'], 3)}")

    return {
        "model":            rf_model,
        "scaler":           scaler,
        "auc":              auc,
        "accuracy":         round(report["accuracy"], 3),
        "precision":        round(report["1"]["precision"], 3),
        "recall":           round(report["1"]["recall"], 3),
        "f1":               round(report["1"]["f1-score"], 3),
        "feature_importance": feat_importance,
        "train_size":       len(X_train),
        "test_size":        len(X_test),
    }


# ══════════════════════════════════════════════════════════════════════════════
# 3. Load Saved Model (or retrain if not found)
# ══════════════════════════════════════════════════════════════════════════════
def load_or_train_model(df: pd.DataFrame) -> tuple:
    """Load saved model from disk, or train a fresh one."""
    if os.path.exists(MODEL_FILE) and os.path.exists(SCALER_FILE):
        model  = joblib.load(MODEL_FILE)
        scaler = joblib.load(SCALER_FILE)
        return model, scaler
    else:
        result = train_model(df)
        return result["model"], result["scaler"]


# ══════════════════════════════════════════════════════════════════════════════
# 4. Predict Failure Risk for Each Machine (Latest Sensor Readings)
# ══════════════════════════════════════════════════════════════════════════════
def predict_failure_risk(df: pd.DataFrame, model, scaler) -> pd.DataFrame:
    """
    For each machine, take its latest sensor snapshot and predict failure probability.

    Returns a DataFrame sorted by failure_probability descending.
    """
    # Use the last 3 days' average to smooth noise
    df["date"] = pd.to_datetime(df["date"])
    latest_date = df["date"].max()
    recent      = df[df["date"] >= latest_date - pd.Timedelta(days=3)]

    snapshot = recent.groupby(["machine_id", "machine_name"]).agg(
        temperature_c     = ("temperature_c",    "mean"),
        vibration_mms     = ("vibration_mms",    "mean"),
        runtime_hours     = ("runtime_hours",    "mean"),
        previous_failures = ("previous_failures", "max"),
    ).reset_index()

    # Scale features
    X       = snapshot[FEATURE_COLS]
    X_scaled = scaler.transform(X)

    # Predict probabilities
    probs   = model.predict_proba(X_scaled)[:, 1]
    snapshot["failure_probability"] = (probs * 100).round(1)    # percentage

    # Add risk label + css class
    snapshot[["risk_label", "risk_class"]] = snapshot["failure_probability"].apply(
        lambda p: pd.Series(risk_label(p / 100))
    )

    return snapshot.sort_values("failure_probability", ascending=False).reset_index(drop=True)


# ══════════════════════════════════════════════════════════════════════════════
# 5. Trend: How has each machine's risk evolved over the past 30 days?
# ══════════════════════════════════════════════════════════════════════════════
def compute_risk_trend(df: pd.DataFrame, model, scaler) -> pd.DataFrame:
    """
    Compute rolling 7-day average failure probability per machine over time.
    Returns a long-format DataFrame: date × machine_id × probability.
    """
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])

    results = []
    for mid in df["machine_id"].unique():
        sub = df[df["machine_id"] == mid].sort_values("date")

        # 7-day rolling window predictions
        for i in range(6, len(sub)):
            window = sub.iloc[max(0, i-6): i+1]
            avg_row = {
                "temperature_c":     window["temperature_c"].mean(),
                "vibration_mms":     window["vibration_mms"].mean(),
                "runtime_hours":     window["runtime_hours"].mean(),
                "previous_failures": window["previous_failures"].max(),
            }
            X_row   = pd.DataFrame([avg_row])[FEATURE_COLS]
            X_scaled = scaler.transform(X_row)
            prob    = model.predict_proba(X_scaled)[0, 1] * 100

            results.append({
                "date":       sub.iloc[i]["date"],
                "machine_id": mid,
                "machine_name": sub.iloc[i]["machine_name"],
                "risk_pct":   round(prob, 1),
            })

    return pd.DataFrame(results)


# ══════════════════════════════════════════════════════════════════════════════
# 6. Master Pipeline — call this from app.py
# ══════════════════════════════════════════════════════════════════════════════
def run_maintenance_pipeline(force_retrain: bool = False) -> dict:
    """
    Full pipeline: load data → train/load model → predict → return results dict.

    Args:
        force_retrain: if True, retrain even if saved model exists

    Returns dict with all prediction outputs needed by the dashboard.
    """
    # Load or generate sensor data
    if os.path.exists(SENSOR_FILE):
        df = pd.read_csv(SENSOR_FILE)
    else:
        df = generate_sensor_data()

    # Train or load model
    if force_retrain or not os.path.exists(MODEL_FILE):
        metrics = train_model(df)
        model, scaler = metrics["model"], metrics["scaler"]
    else:
        model, scaler = load_or_train_model(df)
        # Recompute metrics for display
        from sklearn.model_selection import train_test_split
        X = df[FEATURE_COLS]
        y = df[TARGET_COL]
        _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        X_test_s = scaler.transform(X_test)
        y_proba  = model.predict_proba(X_test_s)[:, 1]
        y_pred   = model.predict(X_test_s)
        report   = classification_report(y_test, y_pred, output_dict=True)
        metrics  = {
            "auc":       round(roc_auc_score(y_test, y_proba), 3),
            "accuracy":  round(report["accuracy"], 3),
            "precision": round(report["1"]["precision"], 3),
            "recall":    round(report["1"]["recall"], 3),
            "f1":        round(report["1"]["f1-score"], 3),
            "feature_importance": dict(zip(FEATURE_COLS, model.feature_importances_.round(4))),
            "train_size": int(len(df) * 0.8),
            "test_size":  int(len(df) * 0.2),
        }

    # Predictions
    predictions  = predict_failure_risk(df, model, scaler)
    risk_trend   = compute_risk_trend(df, model, scaler)

    return {
        "sensor_df":   df,
        "predictions": predictions,
        "risk_trend":  risk_trend,
        "metrics":     metrics,
        "model":       model,
        "scaler":      scaler,
    }
