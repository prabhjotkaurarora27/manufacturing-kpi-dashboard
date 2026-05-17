"""
charts.py
---------
All Plotly chart functions for the Manufacturing KPI Dashboard.
Each function returns a Plotly Figure object ready for st.plotly_chart().
"""

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

# ─── Consistent color palette ──────────────────────────────────────────────
COLORS = {
    "primary":   "#4F8EF7",    # Blue
    "success":   "#2DD4BF",    # Teal
    "warning":   "#F59E0B",    # Amber
    "danger":    "#EF4444",    # Red
    "purple":    "#A78BFA",    # Purple
    "light":     "#94A3B8",    # Slate
    "shifts":    {"Morning": "#4F8EF7", "Afternoon": "#F59E0B", "Night": "#A78BFA"},
    "palette":   px.colors.qualitative.Set2,
}

TEMPLATE = "plotly_dark"   # Dark themed charts throughout


# ══════════════════════════════════════════════════════════════════════════════
# 1. Production Charts
# ══════════════════════════════════════════════════════════════════════════════

def bar_chart_production_trend(df: pd.DataFrame, freq: str = "Daily") -> go.Figure:
    """
    Bar chart showing production output over time.
    freq: 'Daily', 'Weekly', or 'Monthly'
    """
    if df.empty:
        return go.Figure()

    if freq == "Daily":
        grouped = df.groupby("date")["units_produced"].sum().reset_index()
        x_col, title_suffix = "date", "Daily Production Output"
    elif freq == "Weekly":
        grouped = df.groupby("week")["units_produced"].sum().reset_index()
        grouped.columns = ["week", "units_produced"]
        grouped["date"] = grouped["week"].apply(lambda w: f"Week {w}")
        x_col, title_suffix = "date", "Weekly Production Output"
    else:  # Monthly
        grouped = df.groupby("month")["units_produced"].sum().reset_index()
        x_col, title_suffix = "month", "Monthly Production Output"

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x           = grouped[x_col],
        y           = grouped["units_produced"],
        marker_color= COLORS["primary"],
        name        = "Units Produced",
        hovertemplate = "<b>%{x}</b><br>Units: %{y:,}<extra></extra>",
    ))

    fig.update_layout(
        template    = TEMPLATE,
        title       = dict(text=title_suffix, font=dict(size=16)),
        xaxis_title = "Period",
        yaxis_title = "Units Produced",
        bargap      = 0.3,
        height      = 380,
    )
    return fig


def line_chart_target_vs_actual(df: pd.DataFrame) -> go.Figure:
    """Line chart comparing target units vs actual units produced per day."""
    if df.empty:
        return go.Figure()

    daily = df.groupby("date")[["units_produced", "target_units"]].sum().reset_index()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["target_units"],
        name="Target", line=dict(color=COLORS["warning"], dash="dash", width=2),
        hovertemplate="<b>Target</b>: %{y:,}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["units_produced"],
        name="Achieved", line=dict(color=COLORS["success"], width=2.5),
        fill="tonexty", fillcolor="rgba(45,212,191,0.1)",
        hovertemplate="<b>Achieved</b>: %{y:,}<extra></extra>",
    ))

    fig.update_layout(
        template    = TEMPLATE,
        title       = "Target vs Achieved Production",
        xaxis_title = "Date",
        yaxis_title = "Units",
        legend      = dict(orientation="h", y=1.1),
        height      = 380,
    )
    return fig


def gauge_chart_achievement(achievement_pct: float) -> go.Figure:
    """Gauge chart showing overall production target achievement."""
    color = COLORS["success"] if achievement_pct >= 95 else \
            COLORS["warning"] if achievement_pct >= 80 else COLORS["danger"]

    fig = go.Figure(go.Indicator(
        mode  = "gauge+number+delta",
        value = achievement_pct,
        delta = {"reference": 100, "valueformat": ".1f"},
        number= {"suffix": "%", "font": {"size": 40}},
        gauge = {
            "axis":  {"range": [0, 120], "tickwidth": 1},
            "bar":   {"color": color, "thickness": 0.25},
            "steps": [
                {"range": [0,   80],  "color": "rgba(239,68,68,0.2)"},
                {"range": [80,  100], "color": "rgba(245,158,11,0.2)"},
                {"range": [100, 120], "color": "rgba(45,212,191,0.2)"},
            ],
            "threshold": {
                "line":      {"color": "white", "width": 3},
                "thickness": 0.8,
                "value":     100,
            },
        },
        title = {"text": "Target Achievement", "font": {"size": 16}},
    ))
    fig.update_layout(template=TEMPLATE, height=300)
    return fig


def heatmap_shift_line(df: pd.DataFrame) -> go.Figure:
    """Heatmap of units produced by shift × production line."""
    if df.empty:
        return go.Figure()

    pivot = df.groupby(["shift", "line_id"])["units_produced"].sum().unstack(fill_value=0)

    fig = go.Figure(go.Heatmap(
        z           = pivot.values,
        x           = pivot.columns.tolist(),
        y           = pivot.index.tolist(),
        colorscale  = "Blues",
        hovertemplate = "Shift: %{y}<br>Line: %{x}<br>Units: %{z:,}<extra></extra>",
        showscale   = True,
    ))
    fig.update_layout(
        template    = TEMPLATE,
        title       = "Production Heatmap: Shift × Line",
        xaxis_title = "Production Line",
        yaxis_title = "Shift",
        height      = 320,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 2. Defect Charts
# ══════════════════════════════════════════════════════════════════════════════

def pie_chart_defect_types(df: pd.DataFrame) -> go.Figure:
    """Donut pie chart of defect types by defective unit count."""
    if df.empty:
        return go.Figure()

    by_type = df.groupby("defect_type")["defective_units"].sum().reset_index()

    fig = go.Figure(go.Pie(
        labels       = by_type["defect_type"],
        values       = by_type["defective_units"],
        hole         = 0.45,
        marker_colors= COLORS["palette"],
        hovertemplate= "<b>%{label}</b><br>Defective Units: %{value:,}<br>Share: %{percent}<extra></extra>",
    ))
    fig.update_layout(
        template= TEMPLATE,
        title   = "Defect Distribution by Type",
        legend  = dict(orientation="h", y=-0.15),
        height  = 380,
    )
    return fig


def line_chart_defect_trend(df: pd.DataFrame) -> go.Figure:
    """Line chart showing daily defect percentage over time."""
    if df.empty:
        return go.Figure()

    daily = df.groupby("date").apply(
        lambda x: round(x["defective_units"].sum() / x["total_units"].sum() * 100, 2),
        include_groups=False,
    ).reset_index()
    daily.columns = ["date", "defect_pct"]

    # 7-day rolling average
    daily["rolling_avg"] = daily["defect_pct"].rolling(window=7, min_periods=1).mean().round(2)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["defect_pct"],
        name="Daily Defect %", line=dict(color=COLORS["danger"], width=1.5),
        opacity=0.5,
        hovertemplate="<b>%{x}</b><br>Defect: %{y:.2f}%<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["rolling_avg"],
        name="7-Day Avg", line=dict(color=COLORS["warning"], width=2.5),
        hovertemplate="<b>%{x}</b><br>7-Day Avg: %{y:.2f}%<extra></extra>",
    ))
    # Target line at 3%
    fig.add_hline(y=3, line_dash="dash", line_color=COLORS["success"], annotation_text="Target (3%)")

    fig.update_layout(
        template    = TEMPLATE,
        title       = "Defect Rate Trend Over Time",
        xaxis_title = "Date",
        yaxis_title = "Defect %",
        legend      = dict(orientation="h", y=1.1),
        height      = 380,
    )
    return fig


def bar_chart_defect_by_type(df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of defective unit counts per defect type."""
    if df.empty:
        return go.Figure()

    by_type = df.groupby("defect_type")["defective_units"].sum().sort_values().reset_index()

    fig = go.Figure(go.Bar(
        x           = by_type["defective_units"],
        y           = by_type["defect_type"],
        orientation = "h",
        marker_color= COLORS["palette"][:len(by_type)],
        hovertemplate = "<b>%{y}</b><br>Defective: %{x:,}<extra></extra>",
    ))
    fig.update_layout(
        template    = TEMPLATE,
        title       = "Defective Units by Type",
        xaxis_title = "Defective Units",
        yaxis_title = "",
        height      = 360,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 3. Downtime Charts
# ══════════════════════════════════════════════════════════════════════════════

def bar_chart_downtime_by_machine(df: pd.DataFrame) -> go.Figure:
    """Bar chart of total downtime hours per machine."""
    if df.empty:
        return go.Figure()

    by_machine = df.groupby(["machine_id", "machine_name"])["downtime_hours"].sum().reset_index()
    by_machine = by_machine.sort_values("downtime_hours", ascending=False)
    by_machine["label"] = by_machine["machine_id"] + " - " + by_machine["machine_name"]

    # Color worst machine red, others blue
    colors = [COLORS["danger"] if i == 0 else COLORS["primary"]
              for i in range(len(by_machine))]

    fig = go.Figure(go.Bar(
        x           = by_machine["label"],
        y           = by_machine["downtime_hours"],
        marker_color= colors,
        hovertemplate = "<b>%{x}</b><br>Downtime: %{y:.1f} hrs<extra></extra>",
    ))
    fig.update_layout(
        template    = TEMPLATE,
        title       = "Total Downtime Hours by Machine",
        xaxis_title = "Machine",
        yaxis_title = "Downtime (Hours)",
        xaxis_tickangle = -35,
        height      = 400,
    )
    return fig


def line_chart_downtime_trend(df: pd.DataFrame) -> go.Figure:
    """Daily total downtime trend line."""
    if df.empty:
        return go.Figure()

    daily = df.groupby("date")["downtime_hours"].sum().reset_index()
    daily["rolling"] = daily["downtime_hours"].rolling(window=7, min_periods=1).mean().round(2)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=daily["date"], y=daily["downtime_hours"],
        name="Daily Downtime", marker_color=COLORS["danger"], opacity=0.5,
    ))
    fig.add_trace(go.Scatter(
        x=daily["date"], y=daily["rolling"],
        name="7-Day Avg", line=dict(color=COLORS["warning"], width=2),
    ))
    fig.update_layout(
        template    = TEMPLATE,
        title       = "Daily Downtime Trend",
        xaxis_title = "Date",
        yaxis_title = "Hours",
        height      = 360,
        barmode     = "overlay",
        legend      = dict(orientation="h", y=1.1),
    )
    return fig


def bar_chart_failure_frequency(df: pd.DataFrame) -> go.Figure:
    """Bar chart of failure event counts per machine."""
    if df.empty:
        return go.Figure()

    freq = df.groupby("machine_id").size().sort_values(ascending=False).reset_index()
    freq.columns = ["machine_id", "failure_count"]

    fig = go.Figure(go.Bar(
        x           = freq["machine_id"],
        y           = freq["failure_count"],
        marker_color= COLORS["purple"],
        hovertemplate = "<b>%{x}</b><br>Failures: %{y}<extra></extra>",
    ))
    fig.update_layout(
        template    = TEMPLATE,
        title       = "Failure Frequency by Machine",
        xaxis_title = "Machine ID",
        yaxis_title = "Number of Failures",
        height      = 360,
    )
    return fig


def pie_chart_failure_reasons(df: pd.DataFrame) -> go.Figure:
    """Donut chart for failure reason distribution."""
    if df.empty:
        return go.Figure()

    reasons = df["failure_reason"].value_counts().reset_index()
    reasons.columns = ["reason", "count"]

    fig = go.Figure(go.Pie(
        labels       = reasons["reason"],
        values       = reasons["count"],
        hole         = 0.45,
        marker_colors= COLORS["palette"],
    ))
    fig.update_layout(
        template= TEMPLATE,
        title   = "Failure Reason Distribution",
        legend  = dict(orientation="h", y=-0.2),
        height  = 380,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 4. Inventory Charts
# ══════════════════════════════════════════════════════════════════════════════

def area_chart_inventory(df: pd.DataFrame, component: str = None) -> go.Figure:
    """Area chart showing stock level over time for one or all components."""
    if df.empty:
        return go.Figure()

    fig = go.Figure()
    components = [component] if component else df["component"].unique()

    for comp in components:
        sub = df[df["component"] == comp].sort_values("date")
        fig.add_trace(go.Scatter(
            x    = sub["date"],
            y    = sub["stock_level"],
            name = comp,
            mode = "lines",
            stackgroup = "one" if not component else None,
            hovertemplate = f"<b>{comp}</b><br>Date: %{{x}}<br>Stock: %{{y:,}}<extra></extra>",
        ))

    fig.update_layout(
        template    = TEMPLATE,
        title       = f"Inventory Stock Level — {'All Components' if not component else component}",
        xaxis_title = "Date",
        yaxis_title = "Stock Level (Units)",
        legend      = dict(orientation="h", y=-0.25, font=dict(size=10)),
        height      = 400,
    )
    return fig


def bar_chart_low_stock(df: pd.DataFrame) -> go.Figure:
    """Bar chart of current stock levels vs reorder points."""
    if df.empty:
        return go.Figure()

    latest = df[df["date"] == df["date"].max()].sort_values("stock_level")

    colors = [
        COLORS["danger"] if row["stock_level"] < row["reorder_point"] else COLORS["success"]
        for _, row in latest.iterrows()
    ]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name         = "Current Stock",
        x            = latest["component"],
        y            = latest["stock_level"],
        marker_color = colors,
        hovertemplate= "<b>%{x}</b><br>Stock: %{y:,}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        name = "Reorder Point",
        x    = latest["component"],
        y    = latest["reorder_point"],
        mode = "markers+lines",
        line = dict(color=COLORS["warning"], dash="dash"),
        marker = dict(symbol="diamond", size=8, color=COLORS["warning"]),
    ))

    fig.update_layout(
        template    = TEMPLATE,
        title       = "Current Stock vs Reorder Points",
        xaxis_title = "Component",
        yaxis_title = "Units",
        xaxis_tickangle = -30,
        height      = 400,
        barmode     = "group",
        legend      = dict(orientation="h", y=1.1),
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 5. Employee Productivity Charts
# ══════════════════════════════════════════════════════════════════════════════

def bar_chart_team_performance(df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart of total units by team and shift."""
    if df.empty:
        return go.Figure()

    grouped = df.groupby(["team", "shift"])["units_produced"].sum().reset_index()

    fig = px.bar(
        grouped,
        x          = "team",
        y          = "units_produced",
        color      = "shift",
        barmode    = "group",
        template   = TEMPLATE,
        title      = "Team Performance by Shift",
        labels     = {"units_produced": "Total Units", "team": "Team", "shift": "Shift"},
        color_discrete_map = COLORS["shifts"],
    )
    fig.update_layout(height=380, legend=dict(orientation="h", y=1.1))
    return fig


def scatter_employee_efficiency(df: pd.DataFrame) -> go.Figure:
    """Scatter plot of hours worked vs units produced per employee."""
    if df.empty:
        return go.Figure()

    emp_agg = df.groupby(["employee_id", "team"]).agg(
        avg_hours  = ("hours_worked",   "mean"),
        avg_units  = ("units_produced", "mean"),
    ).reset_index()

    fig = px.scatter(
        emp_agg,
        x          = "avg_hours",
        y          = "avg_units",
        color      = "team",
        hover_name = "employee_id",
        title      = "Employee Efficiency: Hours vs Units Produced",
        template   = TEMPLATE,
        labels     = {"avg_hours": "Avg Hours Worked", "avg_units": "Avg Units Produced"},
    )
    fig.update_traces(marker=dict(size=9, opacity=0.8))
    fig.update_layout(height=400, legend=dict(orientation="h", y=1.1))
    return fig


def line_chart_productivity_trend(df: pd.DataFrame) -> go.Figure:
    """Line chart showing daily average units per employee over time."""
    if df.empty:
        return go.Figure()

    daily = df.groupby(["date", "team"])["units_produced"].mean().round(1).reset_index()

    fig = px.line(
        daily,
        x        = "date",
        y        = "units_produced",
        color    = "team",
        template = TEMPLATE,
        title    = "Daily Avg Units Per Employee — by Team",
        labels   = {"units_produced": "Avg Units", "date": "Date"},
    )
    fig.update_layout(height=380, legend=dict(orientation="h", y=1.1))
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 6. Forecast Chart
# ══════════════════════════════════════════════════════════════════════════════

def line_chart_forecast(historical_df: pd.DataFrame, forecast_df: pd.DataFrame) -> go.Figure:
    """
    Combined chart showing historical production + future forecast with confidence band.
    """
    if historical_df.empty or forecast_df.empty:
        return go.Figure()

    daily_hist = historical_df.groupby("date")["units_produced"].sum().reset_index()

    fig = go.Figure()

    # Historical data
    fig.add_trace(go.Scatter(
        x=daily_hist["date"], y=daily_hist["units_produced"],
        name="Historical", line=dict(color=COLORS["primary"], width=2),
        hovertemplate="<b>%{x}</b><br>Actual: %{y:,}<extra></extra>",
    ))

    # Confidence band (shaded area)
    fig.add_trace(go.Scatter(
        x=list(forecast_df["date"]) + list(forecast_df["date"][::-1]),
        y=list(forecast_df["upper"]) + list(forecast_df["lower"][::-1]),
        fill="toself", fillcolor="rgba(167,139,250,0.15)",
        line=dict(color="rgba(0,0,0,0)"),
        name="Confidence Band", showlegend=True,
    ))

    # Forecast line
    fig.add_trace(go.Scatter(
        x=forecast_df["date"], y=forecast_df["predicted"],
        name="Forecast", line=dict(color=COLORS["purple"], width=2.5, dash="dot"),
        hovertemplate="<b>%{x}</b><br>Forecast: %{y:,}<extra></extra>",
    ))

    # Vertical line separating history from forecast — drawn as a Scatter trace
    # (avoids add_vline datetime axis incompatibilities across Plotly versions)
    split_date = daily_hist["date"].iloc[-1]
    y_max = int(max(daily_hist["units_produced"].max(), forecast_df["upper"].max()) * 1.05)
    fig.add_trace(go.Scatter(
        x=[split_date, split_date],
        y=[0, y_max],
        mode="lines",
        line=dict(color=COLORS["light"], dash="dash", width=1.5),
        name="Forecast Start",
        showlegend=True,
        hoverinfo="skip",
    ))

    fig.update_layout(
        template    = TEMPLATE,
        title       = "Production Forecast — Next 30 Days",
        xaxis_title = "Date",
        yaxis_title = "Units Produced",
        height      = 420,
        legend      = dict(orientation="h", y=1.1),
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 7. Predictive Maintenance Charts
# ══════════════════════════════════════════════════════════════════════════════

def bar_chart_failure_risk(predictions_df):
    """Horizontal bar chart: failure probability % per machine, colour-coded by risk level."""
    if predictions_df.empty:
        return go.Figure()
    df = predictions_df.sort_values("failure_probability", ascending=True).copy()
    df["label"] = df["machine_id"] + " — " + df["machine_name"]
    def bar_color(p):
        if p >= 70: return "#ef4444"
        if p >= 45: return "#f97316"
        if p >= 25: return "#f59e0b"
        return "#10b981"
    colors = [bar_color(p) for p in df["failure_probability"]]
    fig = go.Figure(go.Bar(
        x=df["failure_probability"], y=df["label"], orientation="h",
        marker_color=colors,
        text=df["failure_probability"].apply(lambda p: f"{p:.1f}%"),
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>Failure Risk: %{x:.1f}%<extra></extra>",
    ))
    fig.update_layout(
        template=TEMPLATE, title="Machine Failure Risk Probability (AI Prediction)",
        xaxis_title="Failure Probability (%)", xaxis=dict(range=[0, 118]),
        height=420, margin=dict(r=60),
    )
    return fig


def gauge_chart_machine_risk(machine_id, machine_name, probability):
    """Individual risk gauge for one machine."""
    color = "#ef4444" if probability >= 70 else "#f97316" if probability >= 45 else "#f59e0b" if probability >= 25 else "#10b981"
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=probability,
        number={"suffix": "%", "font": {"size": 26, "color": color}},
        gauge={
            "axis": {"range": [0, 100], "ticksuffix": "%"},
            "bar":  {"color": color, "thickness": 0.28},
            "steps": [
                {"range": [0,  25], "color": "rgba(16,185,129,0.15)"},
                {"range": [25, 45], "color": "rgba(245,158,11,0.15)"},
                {"range": [45, 70], "color": "rgba(249,115,22,0.15)"},
                {"range": [70,100], "color": "rgba(239,68,68,0.15)"},
            ],
            "threshold": {"line": {"color": "white", "width": 2}, "thickness": 0.75, "value": probability},
        },
        title={"text": f"{machine_id}<br><span style='font-size:0.7em;color:#94a3b8'>{machine_name}</span>", "font": {"size": 12}},
    ))
    fig.update_layout(template=TEMPLATE, height=210, margin=dict(t=55, b=5, l=15, r=15))
    return fig


def line_chart_risk_trend(trend_df, selected_machines=None):
    """Multi-line rolling failure risk trend per machine over time."""
    if trend_df.empty:
        return go.Figure()
    if selected_machines:
        trend_df = trend_df[trend_df["machine_id"].isin(selected_machines)]
    trend_df = trend_df.copy()
    trend_df["date"] = pd.to_datetime(trend_df["date"])
    palette = ["#ef4444","#f97316","#f59e0b","#10b981","#3b82f6","#a855f7","#06b6d4","#ec4899","#84cc16","#94a3b8"]
    fig = go.Figure()
    for i, mid in enumerate(trend_df["machine_id"].unique()):
        sub   = trend_df[trend_df["machine_id"] == mid].sort_values("date")
        mname = sub["machine_name"].iloc[0]
        fig.add_trace(go.Scatter(
            x=sub["date"], y=sub["risk_pct"],
            name=f"{mid} — {mname}",
            line=dict(color=palette[i % len(palette)], width=2),
            hovertemplate=f"<b>{mid}</b><br>%{{x|%b %d}}<br>Risk: %{{y:.1f}}%<extra></extra>",
        ))
    fig.add_hrect(y0=70, y1=100, fillcolor="rgba(239,68,68,0.07)", line_width=0, annotation_text="Critical Zone", annotation_font_color="#ef4444")
    fig.add_hrect(y0=45, y1=70,  fillcolor="rgba(249,115,22,0.06)", line_width=0)
    fig.add_hline(y=70, line_dash="dot", line_color="#ef4444", line_width=1)
    fig.add_hline(y=45, line_dash="dot", line_color="#f97316", line_width=1)
    fig.update_layout(
        template=TEMPLATE, title="Machine Failure Risk — 7-Day Rolling Trend",
        xaxis_title="Date", yaxis_title="Failure Probability (%)",
        yaxis=dict(range=[0, 105]), height=420,
        legend=dict(orientation="h", y=-0.3, font=dict(size=10)),
    )
    return fig


def bar_chart_feature_importance(importance_dict):
    """Horizontal bar chart of RandomForest feature importances."""
    labels_map = {
        "temperature_c": "Temperature (°C)", "vibration_mms": "Vibration (mm/s)",
        "runtime_hours": "Daily Runtime (hrs)", "previous_failures": "Historical Failures",
    }
    items    = sorted(importance_dict.items(), key=lambda x: x[1])
    features = [labels_map.get(k, k) for k, _ in items]
    values   = [v * 100 for _, v in items]
    fig = go.Figure(go.Bar(
        x=values, y=features, orientation="h",
        marker_color=["#3b82f6","#a855f7","#f59e0b","#ef4444"],
        text=[f"{v:.1f}%" for v in values], textposition="outside",
        hovertemplate="<b>%{y}</b><br>Importance: %{x:.1f}%<extra></extra>",
    ))
    fig.update_layout(
        template=TEMPLATE, title="Feature Importance — What Drives Machine Failure?",
        xaxis_title="Importance (%)", xaxis=dict(range=[0, max(values) * 1.25]), height=300,
    )
    return fig


def line_chart_sensor_history(sensor_df, machine_id):
    """Temperature + Vibration history for one machine, with failure markers."""
    if sensor_df.empty:
        return go.Figure()
    df = sensor_df[sensor_df["machine_id"] == machine_id].copy()
    df["date"] = pd.to_datetime(df["date"])
    failures = df[df["failure_occurred"] == 1]
    mname = df["machine_name"].iloc[0] if not df.empty else machine_id
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
        subplot_titles=("Temperature (deg C)", "Vibration (mm/s)"), vertical_spacing=0.12)
    fig.add_trace(go.Scatter(x=df["date"], y=df["temperature_c"], name="Temperature",
        line=dict(color="#f97316", width=1.8),
        hovertemplate="%{x|%b %d}<br>%{y:.1f} degC<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=failures["date"], y=failures["temperature_c"], name="Failure",
        mode="markers", marker=dict(color="#ef4444", size=10, symbol="x"),
        hovertemplate="FAILURE<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(x=df["date"], y=df["vibration_mms"], name="Vibration",
        line=dict(color="#a855f7", width=1.8),
        hovertemplate="%{x|%b %d}<br>%{y:.2f} mm/s<extra></extra>"), row=2, col=1)
    fig.add_trace(go.Scatter(x=failures["date"], y=failures["vibration_mms"],
        name="Failure", mode="markers", marker=dict(color="#ef4444", size=10, symbol="x"),
        showlegend=False, hovertemplate="FAILURE<extra></extra>"), row=2, col=1)
    fig.update_layout(template=TEMPLATE, title=f"Sensor History — {machine_id} ({mname})",
        height=420, legend=dict(orientation="h", y=1.1))
    return fig
