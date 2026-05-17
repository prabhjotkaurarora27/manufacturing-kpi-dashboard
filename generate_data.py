"""
generate_data.py
----------------
This script generates realistic simulated datasets for the
Manufacturing KPI Analytics Dashboard (Tractor Plant Simulation).

Run once to create all CSV files inside the /data folder.
"""

import pandas as pd
import numpy as np
import os
from datetime import date, timedelta

# ─── Reproducibility ──────────────────────────────────────────────────────────
np.random.seed(42)

# ─── Date Range: 1 Jan 2025 → 30 Jun 2025 (181 days) ─────────────────────────
START_DATE = date(2025, 1, 1)
END_DATE   = date(2025, 6, 30)
DATES      = [START_DATE + timedelta(days=i)
              for i in range((END_DATE - START_DATE).days + 1)]

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
# 1. PRODUCTION DATA
# ══════════════════════════════════════════════════════════════════════════════
def generate_production():
    shifts      = ["Morning", "Afternoon", "Night"]
    lines       = ["Line-A", "Line-B", "Line-C", "Line-D"]
    base_target = {"Morning": 85, "Afternoon": 80, "Night": 70}

    rows = []
    for d in DATES:
        # Slightly lower production on Sundays (weekday==6)
        weekend_factor = 0.75 if d.weekday() == 6 else 1.0
        # Random monthly surge in March and June
        month_factor   = 1.10 if d.month in [3, 6] else 1.0

        for shift in shifts:
            for line in lines:
                target = int(base_target[shift] * month_factor)
                noise  = np.random.randint(-12, 13)
                actual = max(0, int(target * weekend_factor + noise))
                rows.append({
                    "date":           d.strftime("%Y-%m-%d"),
                    "shift":          shift,
                    "line_id":        line,
                    "target_units":   target,
                    "units_produced": actual,
                })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "production.csv"), index=False)
    print(f"✅  production.csv  →  {len(df)} rows")


# ══════════════════════════════════════════════════════════════════════════════
# 2. MACHINE DOWNTIME DATA
# ══════════════════════════════════════════════════════════════════════════════
def generate_downtime():
    machines = {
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
    reasons = [
        "Mechanical Failure", "Electrical Fault", "Scheduled Maintenance",
        "Overheating", "Lubrication Issue", "Software Glitch",
        "Operator Error", "Power Outage", "Part Replacement",
    ]
    # M-204 is intentionally the most problematic
    failure_prob = {mid: 0.18 for mid in machines}
    failure_prob["M-204"] = 0.35
    failure_prob["M-102"] = 0.25

    rows = []
    for d in DATES:
        for mid, mname in machines.items():
            if np.random.random() < failure_prob[mid]:
                hours = round(np.random.uniform(0.5, 8.0), 2)
                rows.append({
                    "date":           d.strftime("%Y-%m-%d"),
                    "machine_id":     mid,
                    "machine_name":   mname,
                    "downtime_hours": hours,
                    "failure_reason": np.random.choice(reasons),
                })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "downtime.csv"), index=False)
    print(f"✅  downtime.csv    →  {len(df)} rows")


# ══════════════════════════════════════════════════════════════════════════════
# 3. DEFECTS DATA
# ══════════════════════════════════════════════════════════════════════════════
def generate_defects():
    defect_types = ["Welding", "Paint Finish", "Assembly", "Electrical", "Hydraulic", "Chassis Bend"]
    # Base defect rates per type (probability)
    base_rate = {
        "Welding":       0.035,
        "Paint Finish":  0.028,
        "Assembly":      0.020,
        "Electrical":    0.015,
        "Hydraulic":     0.012,
        "Chassis Bend":  0.008,
    }

    rows = []
    batch_id = 1000
    for d in DATES:
        daily_batches = np.random.randint(3, 7)
        for _ in range(daily_batches):
            total = np.random.randint(40, 100)
            dtype = np.random.choice(defect_types)
            # Defect rate spikes when production is high (weekdays March/June)
            rate_mult = 1.4 if d.month in [3, 6] and d.weekday() < 5 else 1.0
            rate = min(base_rate[dtype] * rate_mult + np.random.uniform(-0.005, 0.01), 0.15)
            defective = max(0, int(total * rate))
            rows.append({
                "date":            d.strftime("%Y-%m-%d"),
                "batch_id":        f"B-{batch_id}",
                "defect_type":     dtype,
                "total_units":     total,
                "defective_units": defective,
            })
            batch_id += 1

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "defects.csv"), index=False)
    print(f"✅  defects.csv     →  {len(df)} rows")


# ══════════════════════════════════════════════════════════════════════════════
# 4. INVENTORY DATA
# ══════════════════════════════════════════════════════════════════════════════
def generate_inventory():
    components = {
        "Engine Block":     {"start": 500, "reorder": 100, "daily_use": 18},
        "Tractor Tyres":    {"start": 800, "reorder": 150, "daily_use": 30},
        "Chassis Frame":    {"start": 300, "reorder":  60, "daily_use": 12},
        "Hydraulic Fluid":  {"start": 600, "reorder": 120, "daily_use": 22},
        "Gear Assembly":    {"start": 400, "reorder":  80, "daily_use": 15},
        "Bolt & Fasteners": {"start": 2000,"reorder": 400, "daily_use": 80},
        "Electrical Wiring":{"start": 350, "reorder":  70, "daily_use": 14},
        "Fuel Tank":        {"start": 250, "reorder":  50, "daily_use": 10},
    }

    rows = []
    stock = {comp: cfg["start"] for comp, cfg in components.items()}

    for d in DATES:
        for comp, cfg in components.items():
            # Consume stock; add replenishment if below reorder point
            consumed = int(cfg["daily_use"] * np.random.uniform(0.7, 1.3))
            stock[comp] = max(0, stock[comp] - consumed)

            # Replenishment arrives every ~10 days
            if stock[comp] < cfg["reorder"] or (d.day % 10 == 0):
                restock = int(cfg["start"] * np.random.uniform(0.4, 0.7))
                stock[comp] += restock

            rows.append({
                "date":           d.strftime("%Y-%m-%d"),
                "component":      comp,
                "stock_level":    stock[comp],
                "reorder_point":  cfg["reorder"],
                "consumed_units": consumed,
            })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "inventory.csv"), index=False)
    print(f"✅  inventory.csv   →  {len(df)} rows")


# ══════════════════════════════════════════════════════════════════════════════
# 5. EMPLOYEE PRODUCTIVITY DATA
# ══════════════════════════════════════════════════════════════════════════════
def generate_employee_productivity():
    teams  = ["Alpha", "Beta", "Gamma", "Delta"]
    shifts = ["Morning", "Afternoon", "Night"]
    # 5 employees per team per shift = 60 total employees
    employees = {
        team: [f"EMP-{team[0]}{str(i).zfill(3)}" for i in range(1, 6)]
        for team in teams
    }
    team_efficiency = {"Alpha": 1.05, "Beta": 0.98, "Gamma": 1.02, "Delta": 0.95}

    rows = []
    for d in DATES:
        if d.weekday() == 6:   # Skeleton crew on Sundays
            continue
        for team in teams:
            for shift in shifts:
                for emp_id in employees[team]:
                    base_units = 12
                    eff = team_efficiency[team]
                    hours = np.random.uniform(7.5, 9.0)
                    units = max(1, int(base_units * eff * np.random.uniform(0.8, 1.2)))
                    rows.append({
                        "date":           d.strftime("%Y-%m-%d"),
                        "employee_id":    emp_id,
                        "team":           team,
                        "shift":          shift,
                        "units_produced": units,
                        "hours_worked":   round(hours, 2),
                    })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, "employee_productivity.csv"), index=False)
    print(f"✅  employee_productivity.csv  →  {len(df)} rows")


# ─── Run all generators ───────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🏭  Generating Manufacturing Dataset...\n")
    generate_production()
    generate_downtime()
    generate_defects()
    generate_inventory()
    generate_employee_productivity()
    print("\n🎉  All datasets created in /data folder!")
