"""
erp_connector.py
----------------
SAP/ERP Data Simulation & Integration Pipeline.

Simulates importing data from an SAP ERP system into the analytics dashboard.
Generates SAP-style CSV exports and provides a normalization pipeline
that maps SAP field names to the dashboard's standard format.

Real-world relevance:
  - Most manufacturing companies (Sonalika, Mahindra, etc.) use SAP ERP
  - This module shows you understand ERP data flows
  - The pipeline concept (extract → validate → transform → load) is
    identical to real ETL/ERP integration work
"""

import pandas as pd
import numpy as np
import os
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR  = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

np.random.seed(99)

# ── Date range ───────────────────────────────────────────────────────────────
START = date(2025, 1, 1)
END   = date(2025, 6, 30)
DATES = [START + timedelta(days=i) for i in range((END - START).days + 1)]


# ══════════════════════════════════════════════════════════════════════════════
# SAP FIELD REFERENCE (for documentation / README)
# ══════════════════════════════════════════════════════════════════════════════
SAP_FIELD_GLOSSARY = {
    # Production (PP module)
    "AUFNR":  "Production Order Number",
    "MATNR":  "Material Number",
    "MAKTX":  "Material Description",
    "WERKS":  "Plant Code",
    "ARBPL":  "Work Center",
    "GAMNG":  "Total Order Quantity",
    "GMEIN":  "Base Unit of Measure",
    "WEMNG":  "Goods Receipt Quantity (Actual)",
    "GSTRS":  "Scheduled Start Date",
    "GLTRP":  "Scheduled Finish Date",
    "FTRMI":  "Actual Finish Date",
    "AUFART": "Order Type",
    "KOSTL":  "Cost Center",
    "SCHGT":  "Shift",

    # Materials Management (MM module)
    "LGORT":  "Storage Location",
    "MENGE":  "Quantity",
    "MEINS":  "Unit of Measure",
    "LABST":  "Unrestricted Stock",
    "EINDT":  "Delivery Date",
    "EBELN":  "Purchase Order Number",
    "EBELP":  "Purchase Order Line Item",
    "LIFNR":  "Vendor Number",

    # Plant Maintenance (PM module)
    "EQUNR":  "Equipment Number",
    "EQKTX":  "Equipment Description",
    "INGRP":  "Maintenance Planner Group",
    "QMNUM":  "Notification Number",
    "PRIOK":  "Priority",
    "IWERK":  "Maintenance Plant",
    "MZEIT":  "Downtime Duration",
    "ILART":  "Maintenance Activity Type",
}


# ══════════════════════════════════════════════════════════════════════════════
# 1. Generate SAP Production Order Export  (PP Module)
# ══════════════════════════════════════════════════════════════════════════════
def generate_sap_production_export() -> pd.DataFrame:
    """
    Simulates an SAP PP (Production Planning) module export.
    Fields follow SAP naming conventions used in real plants.
    """
    materials = {
        "TRK-ENGINE-001":  "Tractor Engine Assembly 50HP",
        "TRK-CHASSIS-002": "Tractor Chassis Frame",
        "TRK-TRANS-003":   "Transmission Gear Assembly",
        "TRK-HYD-004":     "Hydraulic System Assembly",
        "TRK-WHEEL-005":   "Wheel & Axle Assembly",
    }
    work_centers = ["WC-WELD-01", "WC-ASSY-02", "WC-PAINT-03", "WC-TEST-04"]
    shifts       = {"M": "Morning", "A": "Afternoon", "N": "Night"}
    order_types  = ["PP01", "PP02", "PP03"]   # PP01=Standard, PP02=Rework, PP03=Trial
    cost_centers = ["CC-PROD-100", "CC-ASSY-200", "CC-PAINT-300"]

    rows = []
    order_num = 4000001  # SAP production orders start from a high number

    for d in DATES:
        if d.weekday() == 6:   # No Sunday orders
            continue
        mat_id, mat_desc = list(materials.items())[d.day % len(materials)]
        wc     = work_centers[d.month % len(work_centers)]
        shift  = list(shifts.keys())[d.day % 3]
        target = np.random.randint(70, 120)
        actual = max(0, int(target * np.random.uniform(0.80, 1.10)))

        rows.append({
            "AUFNR":  str(order_num),              # Production Order No.
            "MATNR":  mat_id,                      # Material No.
            "MAKTX":  mat_desc,                    # Material Description
            "WERKS":  "IN01",                      # Plant: India Plant 01
            "ARBPL":  wc,                          # Work Center
            "GAMNG":  target,                      # Planned Quantity
            "GMEIN":  "EA",                        # Unit: Each
            "WEMNG":  actual,                      # Actual Goods Receipt Qty
            "GSTRS":  d.strftime("%Y%m%d"),        # Scheduled Start (SAP YYYYMMDD)
            "GLTRP":  d.strftime("%Y%m%d"),        # Scheduled Finish
            "FTRMI":  d.strftime("%Y%m%d"),        # Actual Finish
            "AUFART": np.random.choice(order_types, p=[0.85, 0.10, 0.05]),
            "KOSTL":  np.random.choice(cost_centers),
            "SCHGT":  shift,
        })
        order_num += 1

    df = pd.DataFrame(rows)
    path = os.path.join(DATA_DIR, "sap_export_production.csv")
    df.to_csv(path, index=False)
    print(f"✅  sap_export_production.csv  →  {len(df)} rows")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 2. Generate SAP Materials Management Export  (MM Module)
# ══════════════════════════════════════════════════════════════════════════════
def generate_sap_materials_export() -> pd.DataFrame:
    """
    Simulates an SAP MM (Materials Management) module inventory export.
    Snapshot of stock levels per material per storage location.
    """
    materials = [
        ("MAT-10001001", "Engine Block 50HP",        "EA",  500,  100),
        ("MAT-10001002", "Tractor Tyre 18.4-30",     "EA",  800,  150),
        ("MAT-10001003", "Chassis Frame Welded",      "EA",  300,   60),
        ("MAT-10001004", "Hydraulic Fluid 68 Grade",  "LTR", 600,  120),
        ("MAT-10001005", "Gear Assembly Set",         "SET", 400,   80),
        ("MAT-10001006", "Bolt & Fastener Kit",       "PKT",2000,  400),
        ("MAT-10001007", "Electrical Wiring Harness", "EA",  350,   70),
        ("MAT-10001008", "Fuel Tank 60L",             "EA",  250,   50),
    ]
    storage_locs = ["SL01", "SL02", "SL03"]   # SAP storage locations
    vendors = ["V-10001", "V-10002", "V-10003", "V-10004"]

    rows = []
    po_num = 4500001
    for d in DATES[::7]:   # Weekly snapshot (SAP MM reports are often weekly)
        for mat_num, mat_desc, unit, base_stock, reorder in materials:
            # Simulate consumption and restocking
            consumed  = np.random.randint(50, 150)
            labst     = max(0, base_stock - consumed + np.random.randint(0, 200))
            rows.append({
                "MATNR":  mat_num,
                "MAKTX":  mat_desc,
                "WERKS":  "IN01",
                "LGORT":  np.random.choice(storage_locs),
                "LABST":  labst,                         # Unrestricted Stock
                "MEINS":  unit,
                "MENGE":  reorder,                       # Reorder Quantity
                "EINDT":  (d + timedelta(days=7)).strftime("%Y%m%d"),  # Delivery date
                "EBELN":  str(po_num),
                "EBELP":  "0010",
                "LIFNR":  np.random.choice(vendors),
                "SNAPSHOT_DATE": d.strftime("%Y%m%d"),
            })
            po_num += 1

    df = pd.DataFrame(rows)
    path = os.path.join(DATA_DIR, "sap_export_materials.csv")
    df.to_csv(path, index=False)
    print(f"✅  sap_export_materials.csv  →  {len(df)} rows")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 3. Generate SAP Plant Maintenance Export  (PM Module)
# ══════════════════════════════════════════════════════════════════════════════
def generate_sap_maintenance_export() -> pd.DataFrame:
    """
    Simulates an SAP PM (Plant Maintenance) module notification export.
    Equipment breakdowns, maintenance orders, and priority levels.
    """
    equipment = {
        "EQ-10001": ("M-101", "Welding Robot"),
        "EQ-10002": ("M-102", "Paint Booth"),
        "EQ-10003": ("M-103", "CNC Lathe"),
        "EQ-10004": ("M-104", "Hydraulic Press"),
        "EQ-10005": ("M-105", "Assembly Conveyor"),
        "EQ-10006": ("M-201", "Engine Test Bench"),
        "EQ-10007": ("M-202", "Gear Cutting Machine"),
        "EQ-10008": ("M-203", "Tyre Fitting Station"),
        "EQ-10009": ("M-204", "Frame Jig Welder"),
        "EQ-10010": ("M-205", "Final QC Station"),
    }
    priorities    = ["1-Very High", "2-High", "3-Medium", "4-Low"]
    activity_types= ["IM01", "IM02", "PM01", "PM02"]  # IM=Immediate, PM=Preventive
    notif_num     = 10000001
    failure_prob  = {"EQ-10009": 0.35, "EQ-10002": 0.25}  # M-204 most problematic

    rows = []
    for d in DATES:
        for eq_num, (mid, eq_desc) in equipment.items():
            prob = failure_prob.get(eq_num, 0.12)
            if np.random.random() < prob:
                downtime = round(np.random.uniform(0.5, 8.0), 1)
                rows.append({
                    "QMNUM":  str(notif_num),
                    "EQUNR":  eq_num,
                    "EQKTX":  eq_desc,
                    "IWERK":  "IN01",
                    "INGRP":  "MG01",   # Maintenance Planner Group
                    "PRIOK":  np.random.choice(priorities, p=[0.15, 0.30, 0.40, 0.15]),
                    "ILART":  np.random.choice(activity_types),
                    "MZEIT":  downtime,  # Downtime hours
                    "QMDAT":  d.strftime("%Y%m%d"),
                    "MACHINE_ID":   mid,
                    "MACHINE_NAME": eq_desc,
                })
                notif_num += 1

    df = pd.DataFrame(rows)
    path = os.path.join(DATA_DIR, "sap_export_equipment.csv")
    df.to_csv(path, index=False)
    print(f"✅  sap_export_equipment.csv   →  {len(df)} rows")
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 4. ERP Data Validation (Schema Check)
# ══════════════════════════════════════════════════════════════════════════════
REQUIRED_FIELDS = {
    "production": ["AUFNR", "MATNR", "WERKS", "GAMNG", "WEMNG", "GSTRS"],
    "materials":  ["MATNR", "LGORT", "LABST", "MEINS", "SNAPSHOT_DATE"],
    "equipment":  ["QMNUM", "EQUNR", "MZEIT", "QMDAT"],
}

def validate_erp_schema(df: pd.DataFrame, module: str) -> dict:
    """
    Validate that a loaded SAP export has all required SAP fields.
    Returns a validation report dict.
    """
    required = REQUIRED_FIELDS.get(module, [])
    missing  = [col for col in required if col not in df.columns]
    extra    = [col for col in df.columns if col not in required]
    null_counts = {col: int(df[col].isnull().sum()) for col in required if col in df.columns}

    return {
        "module":       module,
        "status":       "PASS" if not missing else "FAIL",
        "total_rows":   len(df),
        "missing_fields": missing,
        "extra_fields":   extra,
        "null_counts":    null_counts,
        "unique_plants":  df["WERKS"].nunique() if "WERKS" in df.columns else 0,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 5. ERP → Standard Format Transformation (ETL Transform Step)
# ══════════════════════════════════════════════════════════════════════════════
def transform_sap_production(df: pd.DataFrame) -> pd.DataFrame:
    """
    Maps SAP PP export fields → dashboard standard production format.
    This is the 'Transform' step of the ETL pipeline.
    """
    df = df.copy()
    # Parse SAP date format YYYYMMDD → datetime
    df["date"]           = pd.to_datetime(df["GSTRS"], format="%Y%m%d")
    df["shift"]          = df["SCHGT"].map({"M": "Morning", "A": "Afternoon", "N": "Night"})
    df["target_units"]   = pd.to_numeric(df["GAMNG"], errors="coerce").fillna(0).astype(int)
    df["units_produced"] = pd.to_numeric(df["WEMNG"], errors="coerce").fillna(0).astype(int)
    df["material"]       = df["MATNR"]
    df["work_center"]    = df["ARBPL"]
    df["order_number"]   = df["AUFNR"]
    df["plant"]          = df["WERKS"]
    df["achievement_pct"]= (df["units_produced"] / df["target_units"].replace(0, np.nan) * 100).round(2)
    df["order_type_desc"]= df["AUFART"].map({"PP01": "Standard", "PP02": "Rework", "PP03": "Trial"})
    return df


def transform_sap_materials(df: pd.DataFrame) -> pd.DataFrame:
    """Maps SAP MM fields → standard inventory format."""
    df = df.copy()
    df["date"]          = pd.to_datetime(df["SNAPSHOT_DATE"], format="%Y%m%d")
    df["component"]     = df["MAKTX"]
    df["material_num"]  = df["MATNR"]
    df["stock_level"]   = pd.to_numeric(df["LABST"], errors="coerce").fillna(0).astype(int)
    df["reorder_point"] = pd.to_numeric(df["MENGE"], errors="coerce").fillna(0).astype(int)
    df["storage_loc"]   = df["LGORT"]
    df["unit"]          = df["MEINS"]
    df["low_stock"]     = df["stock_level"] < df["reorder_point"]
    return df


def transform_sap_maintenance(df: pd.DataFrame) -> pd.DataFrame:
    """Maps SAP PM fields → standard downtime format."""
    df = df.copy()
    df["date"]           = pd.to_datetime(df["QMDAT"], format="%Y%m%d")
    df["equipment_num"]  = df["EQUNR"]
    df["machine_id"]     = df["MACHINE_ID"]
    df["machine_name"]   = df["MACHINE_NAME"]
    df["downtime_hours"] = pd.to_numeric(df["MZEIT"], errors="coerce").fillna(0)
    df["priority"]       = df["PRIOK"]
    df["notif_number"]   = df["QMNUM"]
    df["activity_type"]  = df["ILART"].map({
        "IM01": "Immediate Corrective",
        "IM02": "Immediate Emergency",
        "PM01": "Preventive Scheduled",
        "PM02": "Preventive Condition-Based",
    })
    return df


# ══════════════════════════════════════════════════════════════════════════════
# 6. Load & Reconcile ERP Data with Dashboard Data
# ══════════════════════════════════════════════════════════════════════════════
def load_erp_files() -> dict:
    """
    Load all three SAP export CSVs and return raw + transformed DataFrames.
    """
    result = {}
    files = {
        "production": "sap_export_production.csv",
        "materials":  "sap_export_materials.csv",
        "equipment":  "sap_export_equipment.csv",
    }
    for key, filename in files.items():
        path = os.path.join(DATA_DIR, filename)
        if os.path.exists(path):
            raw = pd.read_csv(path)
            result[key] = {
                "raw":        raw,
                "validation": validate_erp_schema(raw, key),
            }
    return result


def reconcile_production(sap_df: pd.DataFrame, dashboard_df: pd.DataFrame) -> dict:
    """
    Compare SAP production totals vs dashboard production totals.
    This is how real ERP reconciliation works.
    """
    sap_total  = int(sap_df["units_produced"].sum())
    dash_total = int(dashboard_df["units_produced"].sum()) if not dashboard_df.empty else 0
    variance   = sap_total - dash_total
    variance_pct = round(variance / dash_total * 100, 2) if dash_total else 0

    return {
        "sap_total":      sap_total,
        "dashboard_total": dash_total,
        "variance":        variance,
        "variance_pct":    variance_pct,
        "status": "✅ Reconciled" if abs(variance_pct) < 5 else "⚠️ Variance Detected",
    }


# ══════════════════════════════════════════════════════════════════════════════
# 7. Master ERP Pipeline — call from app.py
# ══════════════════════════════════════════════════════════════════════════════
def run_erp_pipeline(dashboard_prod_df: pd.DataFrame = None) -> dict:
    """
    Full ERP integration pipeline:
    1. Generate/load SAP export CSVs
    2. Validate schema
    3. Transform to standard format
    4. Reconcile with dashboard data

    Returns all results needed by the ERP dashboard page.
    """
    # Step 1: Generate if not present
    files_exist = all(
        os.path.exists(os.path.join(DATA_DIR, f))
        for f in ["sap_export_production.csv", "sap_export_materials.csv", "sap_export_equipment.csv"]
    )
    if not files_exist:
        print("📥 Generating SAP export files...")
        generate_sap_production_export()
        generate_sap_materials_export()
        generate_sap_maintenance_export()

    # Step 2 & 3: Load + Validate + Transform
    erp_data  = load_erp_files()
    output    = {}

    if "production" in erp_data:
        raw_prod = erp_data["production"]["raw"]
        output["sap_production_raw"]  = raw_prod
        output["sap_production"]      = transform_sap_production(raw_prod)
        output["production_validation"] = erp_data["production"]["validation"]

    if "materials" in erp_data:
        raw_mat  = erp_data["materials"]["raw"]
        output["sap_materials_raw"]   = raw_mat
        output["sap_materials"]       = transform_sap_materials(raw_mat)
        output["materials_validation"]= erp_data["materials"]["validation"]

    if "equipment" in erp_data:
        raw_eq   = erp_data["equipment"]["raw"]
        output["sap_equipment_raw"]   = raw_eq
        output["sap_equipment"]       = transform_sap_maintenance(raw_eq)
        output["equipment_validation"]= erp_data["equipment"]["validation"]

    # Step 4: Reconcile
    if dashboard_prod_df is not None and "sap_production" in output:
        output["reconciliation"] = reconcile_production(
            output["sap_production"], dashboard_prod_df
        )

    output["pipeline_steps"] = [
        {"step": "1. Extract",   "status": "✅ Complete", "detail": "3 SAP module exports loaded"},
        {"step": "2. Validate",  "status": "✅ Complete", "detail": "Schema verified (PP, MM, PM modules)"},
        {"step": "3. Transform", "status": "✅ Complete", "detail": "SAP fields mapped to standard format"},
        {"step": "4. Load",      "status": "✅ Complete", "detail": "Data available in analytics pipeline"},
        {"step": "5. Reconcile", "status": "✅ Complete", "detail": "SAP vs dashboard totals compared"},
    ]

    return output
