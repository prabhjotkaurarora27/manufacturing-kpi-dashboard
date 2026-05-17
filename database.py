"""
database.py
-----------
Handles SQLite database creation, data insertion,
and query execution for the Manufacturing KPI Dashboard.
"""

import sqlite3
import pandas as pd
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "manufacturing_kpi.db")


# ══════════════════════════════════════════════════════════════════════════════
# Database Initialization
# ══════════════════════════════════════════════════════════════════════════════

def init_db():
    """
    Create all tables in the SQLite database if they don't already exist.
    This is called once at app startup.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # ── Production Table ───────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS production (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            date            TEXT NOT NULL,
            shift           TEXT NOT NULL,
            line_id         TEXT NOT NULL,
            target_units    INTEGER,
            units_produced  INTEGER,
            achievement_pct REAL
        )
    """)

    # ── Downtime Table ─────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS downtime (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            date            TEXT NOT NULL,
            machine_id      TEXT NOT NULL,
            machine_name    TEXT,
            downtime_hours  REAL,
            failure_reason  TEXT
        )
    """)

    # ── Defects Table ──────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS defects (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            date             TEXT NOT NULL,
            batch_id         TEXT,
            defect_type      TEXT,
            total_units      INTEGER,
            defective_units  INTEGER,
            defect_pct       REAL
        )
    """)

    # ── Inventory Table ────────────────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            date            TEXT NOT NULL,
            component       TEXT NOT NULL,
            stock_level     INTEGER,
            reorder_point   INTEGER,
            consumed_units  INTEGER,
            low_stock       INTEGER    -- Boolean stored as 0/1
        )
    """)

    # ── Employee Productivity Table ────────────────────────────────────────
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employee_productivity (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            date            TEXT NOT NULL,
            employee_id     TEXT,
            team            TEXT,
            shift           TEXT,
            units_produced  INTEGER,
            hours_worked    REAL,
            units_per_hour  REAL
        )
    """)

    conn.commit()
    conn.close()
    print("✅  Database initialized:", DB_PATH)


# ══════════════════════════════════════════════════════════════════════════════
# Load DataFrames into SQLite
# ══════════════════════════════════════════════════════════════════════════════

def load_to_db(dataframes: dict):
    """
    Insert DataFrame data into corresponding SQLite tables.
    Uses 'replace' strategy to refresh data on each load.

    Args:
        dataframes: dict with keys matching table names
    """
    conn = sqlite3.connect(DB_PATH)

    table_map = {
        "production": "production",
        "downtime":   "downtime",
        "defects":    "defects",
        "inventory":  "inventory",
        "employees":  "employee_productivity",
    }

    for key, table_name in table_map.items():
        df = dataframes.get(key)
        if df is not None and not df.empty:
            # Convert date column back to string for SQLite compatibility
            df_copy = df.copy()
            if "date" in df_copy.columns:
                df_copy["date"] = df_copy["date"].astype(str)

            df_copy.to_sql(
                name      = table_name,
                con       = conn,
                if_exists = "replace",   # Overwrite table each time
                index     = False,
            )
            print(f"  📥  Loaded {len(df_copy):,} rows → {table_name}")

    conn.commit()
    conn.close()


# ══════════════════════════════════════════════════════════════════════════════
# Generic Query Executor
# ══════════════════════════════════════════════════════════════════════════════

def query_db(sql: str, params: tuple = ()) -> pd.DataFrame:
    """
    Execute a SQL query against the SQLite DB and return results as a DataFrame.

    Args:
        sql:    SQL query string
        params: Optional tuple of parameters for parameterized queries

    Returns:
        pandas DataFrame with query results
    """
    conn   = sqlite3.connect(DB_PATH)
    df     = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


# ══════════════════════════════════════════════════════════════════════════════
# Summary Stats Query (for Business Insights)
# ══════════════════════════════════════════════════════════════════════════════

def get_summary_stats() -> dict:
    """
    Run aggregate SQL queries to get high-level summary statistics.
    Returns a dictionary of key metrics.
    """
    try:
        # Total units produced
        total_prod = query_db("SELECT SUM(units_produced) AS total FROM production")
        total_units = int(total_prod["total"].iloc[0]) if not total_prod.empty else 0

        # Overall defect rate
        defect_q = query_db("""
            SELECT
                SUM(defective_units) * 100.0 / SUM(total_units) AS defect_rate
            FROM defects
        """)
        defect_rate = round(float(defect_q["defect_rate"].iloc[0]), 2) if not defect_q.empty else 0.0

        # Machine with most downtime
        worst_machine = query_db("""
            SELECT machine_id, machine_name, SUM(downtime_hours) AS total_hours
            FROM downtime
            GROUP BY machine_id, machine_name
            ORDER BY total_hours DESC
            LIMIT 1
        """)

        # Low stock item count (latest date)
        low_stock_q = query_db("""
            SELECT COUNT(DISTINCT component) AS low_count
            FROM inventory
            WHERE low_stock = 1 AND date = (SELECT MAX(date) FROM inventory)
        """)
        low_stock_count = int(low_stock_q["low_count"].iloc[0]) if not low_stock_q.empty else 0

        return {
            "total_units_produced": total_units,
            "overall_defect_rate":  defect_rate,
            "worst_machine":        worst_machine.iloc[0].to_dict() if not worst_machine.empty else {},
            "low_stock_items":      low_stock_count,
        }

    except Exception as e:
        print(f"⚠️  DB query error: {e}")
        return {}
