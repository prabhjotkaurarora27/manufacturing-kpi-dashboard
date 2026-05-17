"""
data_loader.py
--------------
Handles loading and cleaning of all CSV datasets.
Simulates a REST API data fetch with status messages.
"""

import pandas as pd
import numpy as np
import os
import time
import streamlit as st

# ─── Path resolution ──────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR  = os.path.join(BASE_DIR, "data")

# ─── File paths ───────────────────────────────────────────────────────────────
FILES = {
    "production":            os.path.join(DATA_DIR, "production.csv"),
    "downtime":              os.path.join(DATA_DIR, "downtime.csv"),
    "defects":               os.path.join(DATA_DIR, "defects.csv"),
    "inventory":             os.path.join(DATA_DIR, "inventory.csv"),
    "employee_productivity": os.path.join(DATA_DIR, "employee_productivity.csv"),
}


# ══════════════════════════════════════════════════════════════════════════════
# REST API Simulation
# ══════════════════════════════════════════════════════════════════════════════
def simulate_api_fetch(dataset_name: str, show_status: bool = False) -> dict:
    """
    Simulates fetching data from a REST API endpoint.
    In a real system, this would be an HTTP GET request.

    Returns a dict with status, source, and row_count.
    """
    if show_status:
        with st.spinner(f"📡 Fetching {dataset_name} data from API..."):
            time.sleep(0.3)  # Simulate network latency

    return {
        "status":    200,
        "source":    f"api/v1/manufacturing/{dataset_name}",
        "dataset":   dataset_name,
        "timestamp": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


# ══════════════════════════════════════════════════════════════════════════════
# Individual CSV Loaders with Cleaning
# ══════════════════════════════════════════════════════════════════════════════

def load_production(start_date=None, end_date=None) -> pd.DataFrame:
    """Load and clean production data. Optionally filter by date range."""
    df = pd.read_csv(FILES["production"])

    # ── Data Cleaning ──────────────────────────────────────────────────────
    df["date"]           = pd.to_datetime(df["date"])           # Parse dates
    df["units_produced"] = pd.to_numeric(df["units_produced"], errors="coerce").fillna(0).astype(int)
    df["target_units"]   = pd.to_numeric(df["target_units"],   errors="coerce").fillna(0).astype(int)
    df["shift"]          = df["shift"].str.strip()              # Remove whitespace
    df["line_id"]        = df["line_id"].str.strip()

    # ── Derived columns ────────────────────────────────────────────────────
    df["achievement_pct"] = (df["units_produced"] / df["target_units"].replace(0, np.nan) * 100).round(2)
    df["month"]           = df["date"].dt.to_period("M").astype(str)
    df["week"]            = df["date"].dt.isocalendar().week.astype(int)
    df["weekday"]         = df["date"].dt.day_name()

    # ── Date filter ────────────────────────────────────────────────────────
    if start_date:
        df = df[df["date"] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df["date"] <= pd.Timestamp(end_date)]

    return df.reset_index(drop=True)


def load_downtime(start_date=None, end_date=None) -> pd.DataFrame:
    """Load and clean machine downtime data."""
    df = pd.read_csv(FILES["downtime"])

    df["date"]           = pd.to_datetime(df["date"])
    df["downtime_hours"] = pd.to_numeric(df["downtime_hours"], errors="coerce").fillna(0)
    df["machine_id"]     = df["machine_id"].str.strip()
    df["machine_name"]   = df["machine_name"].str.strip()
    df["failure_reason"] = df["failure_reason"].str.strip()

    df["month"]   = df["date"].dt.to_period("M").astype(str)
    df["week"]    = df["date"].dt.isocalendar().week.astype(int)
    df["weekday"] = df["date"].dt.day_name()

    if start_date:
        df = df[df["date"] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df["date"] <= pd.Timestamp(end_date)]

    return df.reset_index(drop=True)


def load_defects(start_date=None, end_date=None) -> pd.DataFrame:
    """Load and clean defect data."""
    df = pd.read_csv(FILES["defects"])

    df["date"]            = pd.to_datetime(df["date"])
    df["defective_units"] = pd.to_numeric(df["defective_units"], errors="coerce").fillna(0).astype(int)
    df["total_units"]     = pd.to_numeric(df["total_units"],     errors="coerce").fillna(1).astype(int)
    df["defect_type"]     = df["defect_type"].str.strip()

    # Defect percentage per batch
    df["defect_pct"] = (df["defective_units"] / df["total_units"] * 100).round(2)
    df["month"]      = df["date"].dt.to_period("M").astype(str)
    df["week"]       = df["date"].dt.isocalendar().week.astype(int)

    if start_date:
        df = df[df["date"] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df["date"] <= pd.Timestamp(end_date)]

    return df.reset_index(drop=True)


def load_inventory(start_date=None, end_date=None) -> pd.DataFrame:
    """Load and clean inventory data."""
    df = pd.read_csv(FILES["inventory"])

    df["date"]           = pd.to_datetime(df["date"])
    df["stock_level"]    = pd.to_numeric(df["stock_level"],    errors="coerce").fillna(0).astype(int)
    df["reorder_point"]  = pd.to_numeric(df["reorder_point"],  errors="coerce").fillna(0).astype(int)
    df["consumed_units"] = pd.to_numeric(df["consumed_units"], errors="coerce").fillna(0).astype(int)
    df["component"]      = df["component"].str.strip()

    # Flag items below reorder point
    df["low_stock"]      = df["stock_level"] < df["reorder_point"]
    df["month"]          = df["date"].dt.to_period("M").astype(str)

    if start_date:
        df = df[df["date"] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df["date"] <= pd.Timestamp(end_date)]

    return df.reset_index(drop=True)


def load_employee_productivity(start_date=None, end_date=None) -> pd.DataFrame:
    """Load and clean employee productivity data."""
    df = pd.read_csv(FILES["employee_productivity"])

    df["date"]           = pd.to_datetime(df["date"])
    df["units_produced"] = pd.to_numeric(df["units_produced"], errors="coerce").fillna(0).astype(int)
    df["hours_worked"]   = pd.to_numeric(df["hours_worked"],   errors="coerce").fillna(8.0)
    df["employee_id"]    = df["employee_id"].str.strip()
    df["team"]           = df["team"].str.strip()
    df["shift"]          = df["shift"].str.strip()

    # Units per hour (efficiency metric)
    df["units_per_hour"] = (df["units_produced"] / df["hours_worked"].replace(0, np.nan)).round(2)
    df["month"]          = df["date"].dt.to_period("M").astype(str)

    if start_date:
        df = df[df["date"] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df["date"] <= pd.Timestamp(end_date)]

    return df.reset_index(drop=True)


# ══════════════════════════════════════════════════════════════════════════════
# Master Loader — loads all datasets at once
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=300)   # Cache data for 5 minutes to avoid reloads
def load_all_data(start_date=None, end_date=None) -> dict:
    """
    Load and return all datasets as a dictionary of DataFrames.
    Uses Streamlit's caching to avoid reading CSVs on every interaction.
    """
    return {
        "production":   load_production(start_date, end_date),
        "downtime":     load_downtime(start_date, end_date),
        "defects":      load_defects(start_date, end_date),
        "inventory":    load_inventory(start_date, end_date),
        "employees":    load_employee_productivity(start_date, end_date),
    }
