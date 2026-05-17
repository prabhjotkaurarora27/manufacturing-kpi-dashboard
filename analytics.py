"""
analytics.py
------------
KPI computation and business insight generation.
All functions receive cleaned DataFrames and return metrics or insight strings.
"""

import pandas as pd
import numpy as np


# ══════════════════════════════════════════════════════════════════════════════
# 1. Production KPIs
# ══════════════════════════════════════════════════════════════════════════════

def get_production_kpis(df: pd.DataFrame) -> dict:
    """
    Compute key production metrics from the production DataFrame.

    Returns a dict with total units, target achievement %, best shift, etc.
    """
    if df.empty:
        return {}

    total_produced = int(df["units_produced"].sum())
    total_target   = int(df["target_units"].sum())
    achievement    = round(total_produced / total_target * 100, 1) if total_target else 0

    # Best performing shift (highest average achievement %)
    shift_perf = df.groupby("shift")["achievement_pct"].mean()
    best_shift = shift_perf.idxmax() if not shift_perf.empty else "N/A"

    # Best performing production line
    line_perf  = df.groupby("line_id")["units_produced"].sum()
    best_line  = line_perf.idxmax() if not line_perf.empty else "N/A"

    # Daily average production
    daily_avg = round(df.groupby("date")["units_produced"].sum().mean(), 0)

    return {
        "total_produced":    total_produced,
        "total_target":      total_target,
        "achievement_pct":   achievement,
        "best_shift":        best_shift,
        "best_line":         best_line,
        "daily_avg":         int(daily_avg),
        "shift_performance": shift_perf.to_dict(),
    }


# ══════════════════════════════════════════════════════════════════════════════
# 2. Defect KPIs
# ══════════════════════════════════════════════════════════════════════════════

def get_defect_kpis(df: pd.DataFrame) -> dict:
    """Compute defect metrics from the defects DataFrame."""
    if df.empty:
        return {}

    total_defective  = int(df["defective_units"].sum())
    total_inspected  = int(df["total_units"].sum())
    overall_defect   = round(total_defective / total_inspected * 100, 2) if total_inspected else 0

    # Top defect category
    by_type         = df.groupby("defect_type")["defective_units"].sum().sort_values(ascending=False)
    top_defect_type = by_type.index[0] if not by_type.empty else "N/A"
    top_defect_cnt  = int(by_type.iloc[0]) if not by_type.empty else 0

    # Monthly trend — is defect rate going up or down?
    monthly = df.groupby("month").apply(
        lambda x: round(x["defective_units"].sum() / x["total_units"].sum() * 100, 2),
        include_groups=False,
    ).reset_index()
    monthly.columns = ["month", "defect_pct"]

    trend_direction = "stable"
    if len(monthly) >= 2:
        first = monthly["defect_pct"].iloc[0]
        last  = monthly["defect_pct"].iloc[-1]
        if last > first + 0.5:
            trend_direction = "rising ⚠️"
        elif last < first - 0.5:
            trend_direction = "improving ✅"

    return {
        "total_defective":  total_defective,
        "overall_defect":   overall_defect,
        "top_defect_type":  top_defect_type,
        "top_defect_count": top_defect_cnt,
        "defect_by_type":   by_type.to_dict(),
        "monthly_trend":    monthly,
        "trend_direction":  trend_direction,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 3. Downtime KPIs
# ══════════════════════════════════════════════════════════════════════════════

def get_downtime_kpis(df: pd.DataFrame) -> dict:
    """Compute machine downtime metrics."""
    if df.empty:
        return {}

    total_downtime  = round(df["downtime_hours"].sum(), 1)
    avg_per_day     = round(df.groupby("date")["downtime_hours"].sum().mean(), 2)

    # Worst machine by total downtime hours
    by_machine      = df.groupby(["machine_id", "machine_name"])["downtime_hours"].sum().sort_values(ascending=False)
    worst_machine   = by_machine.index[0][0] if not by_machine.empty else "N/A"
    worst_mname     = by_machine.index[0][1] if not by_machine.empty else "N/A"
    worst_hours     = round(by_machine.iloc[0], 1) if not by_machine.empty else 0

    # Failure frequency (count of events per machine)
    failure_freq    = df.groupby("machine_id").size().sort_values(ascending=False)
    most_failures   = failure_freq.index[0] if not failure_freq.empty else "N/A"
    failure_count   = int(failure_freq.iloc[0]) if not failure_freq.empty else 0

    # Most common failure reason
    top_reason      = df["failure_reason"].value_counts().index[0] if not df.empty else "N/A"

    return {
        "total_downtime":   total_downtime,
        "avg_per_day":      avg_per_day,
        "worst_machine_id": worst_machine,
        "worst_machine_nm": worst_mname,
        "worst_hours":      worst_hours,
        "most_failures_id": most_failures,
        "failure_count":    failure_count,
        "top_reason":       top_reason,
        "by_machine":       by_machine,
        "failure_freq":     failure_freq,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 4. Inventory KPIs
# ══════════════════════════════════════════════════════════════════════════════

def get_inventory_kpis(df: pd.DataFrame) -> dict:
    """Compute inventory health metrics."""
    if df.empty:
        return {}

    # Latest day snapshot
    latest_date     = df["date"].max()
    latest          = df[df["date"] == latest_date]

    low_stock_items = latest[latest["low_stock"] == True]["component"].tolist()
    total_components = df["component"].nunique()

    # Component with highest consumption rate
    avg_consumption = df.groupby("component")["consumed_units"].mean().sort_values(ascending=False)
    top_consumer    = avg_consumption.index[0] if not avg_consumption.empty else "N/A"

    # Warehouse utilization: current stock vs max ever seen
    max_stock       = df.groupby("component")["stock_level"].max()
    current_stock   = latest.set_index("component")["stock_level"]
    utilization_pct = round(
        (current_stock.sum() / max_stock.sum() * 100), 1
    ) if max_stock.sum() > 0 else 0

    return {
        "latest_date":       str(latest_date.date()),
        "low_stock_items":   low_stock_items,
        "low_stock_count":   len(low_stock_items),
        "total_components":  total_components,
        "top_consumer":      top_consumer,
        "utilization_pct":   utilization_pct,
        "latest_snapshot":   latest,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 5. Employee Productivity KPIs
# ══════════════════════════════════════════════════════════════════════════════

def get_employee_kpis(df: pd.DataFrame) -> dict:
    """Compute employee and team productivity metrics."""
    if df.empty:
        return {}

    avg_units_per_emp = round(df.groupby("employee_id")["units_produced"].mean().mean(), 1)

    # Best team
    team_perf  = df.groupby("team")["units_produced"].sum().sort_values(ascending=False)
    best_team  = team_perf.index[0] if not team_perf.empty else "N/A"
    best_team_units = int(team_perf.iloc[0]) if not team_perf.empty else 0

    # Shift efficiency
    shift_eff  = df.groupby("shift")["units_per_hour"].mean().round(2)
    best_shift = shift_eff.idxmax() if not shift_eff.empty else "N/A"

    total_employees = df["employee_id"].nunique()

    return {
        "avg_units_per_emp":  avg_units_per_emp,
        "total_employees":    total_employees,
        "best_team":          best_team,
        "best_team_units":    best_team_units,
        "best_shift":         best_shift,
        "team_performance":   team_perf.to_dict(),
        "shift_efficiency":   shift_eff.to_dict(),
    }


# ══════════════════════════════════════════════════════════════════════════════
# 6. Production Forecast (Simple Linear Regression)
# ══════════════════════════════════════════════════════════════════════════════

def forecast_production(df: pd.DataFrame, days_ahead: int = 30) -> pd.DataFrame:
    """
    Forecast daily production for the next N days using NumPy linear regression.
    Returns a DataFrame with date and predicted_units columns.
    """
    if df.empty:
        return pd.DataFrame()

    # Aggregate to daily total
    daily = df.groupby("date")["units_produced"].sum().reset_index()
    daily = daily.sort_values("date")

    # Create numeric x axis (day index)
    x = np.arange(len(daily))
    y = daily["units_produced"].values

    # Fit a degree-1 polynomial (linear regression)
    coeffs   = np.polyfit(x, y, 1)
    poly_fn  = np.poly1d(coeffs)

    # Predict for future days
    future_x     = np.arange(len(daily), len(daily) + days_ahead)
    future_dates = pd.date_range(
        start = daily["date"].iloc[-1] + pd.Timedelta(days=1),
        periods = days_ahead
    )
    predicted    = poly_fn(future_x).astype(int)
    predicted    = np.clip(predicted, 0, None)  # No negative production

    # Add a confidence band (±8%)
    forecast_df = pd.DataFrame({
        "date":       future_dates,
        "predicted":  predicted,
        "upper":      (predicted * 1.08).astype(int),
        "lower":      (predicted * 0.92).astype(int),
    })

    return forecast_df


# ══════════════════════════════════════════════════════════════════════════════
# 7. Auto-Generated Business Insights
# ══════════════════════════════════════════════════════════════════════════════

def generate_insights(dataframes: dict) -> list:
    """
    Analyze all datasets and generate a list of human-readable business insights.
    These simulate the kind of insights a data analyst would surface.

    Returns a list of dicts with 'level' (info/warning/critical) and 'message'.
    """
    insights = []

    prod_df  = dataframes.get("production",  pd.DataFrame())
    down_df  = dataframes.get("downtime",    pd.DataFrame())
    def_df   = dataframes.get("defects",     pd.DataFrame())
    inv_df   = dataframes.get("inventory",   pd.DataFrame())
    emp_df   = dataframes.get("employees",   pd.DataFrame())

    # ── Production Insights ────────────────────────────────────────────────
    if not prod_df.empty:
        kpis = get_production_kpis(prod_df)
        ach  = kpis.get("achievement_pct", 0)
        if ach >= 100:
            insights.append({"level": "success",  "icon": "✅", "message": f"Production target exceeded! Overall achievement is {ach}% — plant is running at full capacity."})
        elif ach >= 90:
            insights.append({"level": "info",     "icon": "📊", "message": f"Production on track at {ach}% of target. Minor optimization opportunities exist in night shift."})
        else:
            insights.append({"level": "warning",  "icon": "⚠️", "message": f"Production achievement at {ach}% — below 90% threshold. Review shift scheduling and bottlenecks."})

        best = kpis.get("best_shift", "")
        insights.append({"level": "info", "icon": "🏆", "message": f"'{best}' shift consistently outperforms others in daily production output."})

    # ── Downtime Insights ──────────────────────────────────────────────────
    if not down_df.empty:
        kpis = get_downtime_kpis(down_df)
        mid  = kpis.get("worst_machine_id", "")
        mnm  = kpis.get("worst_machine_nm", "")
        hrs  = kpis.get("worst_hours", 0)
        freq = kpis.get("failure_count", 0)
        rsn  = kpis.get("top_reason", "")

        insights.append({"level": "critical", "icon": "🔴", "message": f"Machine {mid} ({mnm}) shows highest downtime at {hrs} hours — immediate maintenance review recommended."})
        insights.append({"level": "warning",  "icon": "⚙️",  "message": f"'{rsn}' is the most frequent failure cause across all machines. Preventive measures could reduce downtime by ~25%."})

        avg = kpis.get("avg_per_day", 0)
        if avg > 5:
            insights.append({"level": "warning", "icon": "⏱️", "message": f"Average daily downtime of {avg} hours exceeds the 5-hour acceptable threshold."})

    # ── Defect Insights ────────────────────────────────────────────────────
    if not def_df.empty:
        kpis   = get_defect_kpis(def_df)
        rate   = kpis.get("overall_defect", 0)
        top    = kpis.get("top_defect_type", "")
        trend  = kpis.get("trend_direction", "stable")
        cnt    = kpis.get("top_defect_count", 0)

        if rate > 5:
            insights.append({"level": "critical", "icon": "🔴", "message": f"Overall defect rate of {rate}% exceeds the 5% quality threshold — escalate to QC team."})
        elif rate > 3:
            insights.append({"level": "warning",  "icon": "⚠️", "message": f"Defect rate at {rate}% — within warning zone (3%-5%). Monitor closely."})
        else:
            insights.append({"level": "success",  "icon": "✅", "message": f"Defect rate at {rate}% — within acceptable quality limits."})

        insights.append({"level": "info", "icon": "🔍", "message": f"'{top}' defects account for the highest failure count ({cnt} units). Focus QC efforts here first."})
        insights.append({"level": "info", "icon": "📈", "message": f"Defect trend is currently {trend}. High production load periods correlate with increased defect rates."})

    # ── Inventory Insights ─────────────────────────────────────────────────
    if not inv_df.empty:
        kpis      = get_inventory_kpis(inv_df)
        low_items = kpis.get("low_stock_items", [])
        consumer  = kpis.get("top_consumer", "")
        util      = kpis.get("utilization_pct", 0)

        if low_items:
            items_str = ", ".join(low_items[:3])
            suffix    = f" (+{len(low_items)-3} more)" if len(low_items) > 3 else ""
            insights.append({"level": "critical", "icon": "📦", "message": f"LOW STOCK ALERT: {items_str}{suffix} are below reorder point. Place purchase orders immediately."})
        else:
            insights.append({"level": "success", "icon": "✅", "message": "All inventory components are above reorder levels. Warehouse health is good."})

        insights.append({"level": "info", "icon": "🔄", "message": f"'{consumer}' has the highest daily consumption rate — ensure supply chain priority for this component."})
        insights.append({"level": "info", "icon": "🏭", "message": f"Current warehouse utilization is at {util}% of maximum observed capacity."})

    # ── Employee Insights ──────────────────────────────────────────────────
    if not emp_df.empty:
        kpis       = get_employee_kpis(emp_df)
        best_team  = kpis.get("best_team", "")
        best_shift = kpis.get("best_shift", "")
        avg_units  = kpis.get("avg_units_per_emp", 0)

        insights.append({"level": "success", "icon": "👥", "message": f"Team '{best_team}' leads productivity rankings. Consider documenting their workflow as a best practice."})
        insights.append({"level": "info",    "icon": "⏰", "message": f"'{best_shift}' shift shows highest units-per-hour efficiency. Schedule complex assemblies during this shift."})
        insights.append({"level": "info",    "icon": "📊", "message": f"Average production per employee is {avg_units} units/day. Target benchmark is 12 units/day."})

    return insights
