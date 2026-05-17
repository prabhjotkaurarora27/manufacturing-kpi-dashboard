"""
app.py
------
Main Streamlit application for the Manufacturing KPI Analytics Dashboard.
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
from datetime import date

# ─── Local modules ─────────────────────────────────────────────────────────
from data_loader import load_all_data, simulate_api_fetch
from database   import init_db, load_to_db, get_summary_stats
from analytics  import (get_production_kpis, get_defect_kpis,
                         get_downtime_kpis, get_inventory_kpis,
                         get_employee_kpis, generate_insights, forecast_production)
from charts     import (bar_chart_production_trend, line_chart_target_vs_actual,
                         gauge_chart_achievement, heatmap_shift_line,
                         pie_chart_defect_types, line_chart_defect_trend,
                         bar_chart_defect_by_type, bar_chart_downtime_by_machine,
                         line_chart_downtime_trend, bar_chart_failure_frequency,
                         pie_chart_failure_reasons, area_chart_inventory,
                         bar_chart_low_stock, bar_chart_team_performance,
                         scatter_employee_efficiency, line_chart_productivity_trend,
                         line_chart_forecast,
                         # Predictive Maintenance charts
                         bar_chart_failure_risk, gauge_chart_machine_risk,
                         line_chart_risk_trend, bar_chart_feature_importance,
                         line_chart_sensor_history)
from predictive_maintenance import run_maintenance_pipeline
from erp_connector        import run_erp_pipeline

# ══════════════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title = "Manufacturing KPI Dashboard",
    page_icon  = "🏭",
    layout     = "wide",
    initial_sidebar_state = "expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
# CUSTOM CSS  — Rich Dark Theme with Vibrant Colour Accents
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ── Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── Global reset & base ── */
*, *::before, *::after { font-family: 'Inter', sans-serif; box-sizing: border-box; }

/* Deep navy app background */
.stApp {
    background: linear-gradient(160deg, #060d18 0%, #0a1628 40%, #0d1f35 100%);
    color: #e2e8f0;
}

/* ── Main content area ── */
.main .block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

/* ════════════════════════════════════
   SIDEBAR
════════════════════════════════════ */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #05101e 0%, #0a1a2e 60%, #0d2040 100%) !important;
    border-right: 1px solid rgba(100,180,255,0.12);
}
section[data-testid="stSidebar"] > div { padding-top: 1rem; }

/* Sidebar brand title */
section[data-testid="stSidebar"] h2 {
    color: #60a5fa !important;
    font-weight: 800;
    letter-spacing: -0.02em;
    text-shadow: 0 0 20px rgba(96,165,250,0.4);
}
section[data-testid="stSidebar"] strong {
    color: #94d3fc !important;
    font-size: 0.82rem;
}

/* Sidebar radio buttons */
section[data-testid="stSidebar"] label {
    color: #94a3b8 !important;
    font-size: 0.88rem !important;
    font-weight: 500;
    transition: color 0.2s;
}
section[data-testid="stSidebar"] label:hover { color: #60a5fa !important; }
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #64748b !important;
    font-size: 0.78rem;
}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #475569 !important;
    font-size: 0.75rem;
}

/* Sidebar date labels */
section[data-testid="stSidebar"] h3 {
    color: #7dd3fc !important;
    font-size: 0.85rem !important;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}
section[data-testid="stSidebar"] .stDateInput label {
    color: #94a3b8 !important;
    font-size: 0.8rem !important;
}

/* ════════════════════════════════════
   COLOURFUL KPI CARDS
   Each nth card gets a distinct gradient + glow border
════════════════════════════════════ */
/* Base card style */
div[data-testid="metric-container"] {
    border-radius: 14px;
    padding: 20px 24px;
    position: relative;
    overflow: hidden;
    transition: transform 0.2s, box-shadow 0.2s;
}
div[data-testid="metric-container"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 12px 30px rgba(0,0,0,0.5) !important;
}

/* Card 1 — Electric Blue (Production) */
div[data-testid="column"]:nth-child(1) div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #1a3a6b 0%, #0f2347 100%);
    border: 1px solid rgba(96,165,250,0.45);
    box-shadow: 0 4px 20px rgba(59,130,246,0.25), inset 0 1px 0 rgba(255,255,255,0.06);
}
/* Card 2 — Teal/Cyan (Target) */
div[data-testid="column"]:nth-child(2) div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #0f4a4a 0%, #052e2e 100%);
    border: 1px solid rgba(45,212,191,0.45);
    box-shadow: 0 4px 20px rgba(20,184,166,0.25), inset 0 1px 0 rgba(255,255,255,0.06);
}
/* Card 3 — Amber/Orange (Defect / Warning) */
div[data-testid="column"]:nth-child(3) div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #4a2e0a 0%, #2d1a04 100%);
    border: 1px solid rgba(251,191,36,0.45);
    box-shadow: 0 4px 20px rgba(245,158,11,0.25), inset 0 1px 0 rgba(255,255,255,0.06);
}
/* Card 4 — Red/Coral (Downtime / Alerts) */
div[data-testid="column"]:nth-child(4) div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #4a0f1a 0%, #2d0810 100%);
    border: 1px solid rgba(248,113,113,0.45);
    box-shadow: 0 4px 20px rgba(239,68,68,0.25), inset 0 1px 0 rgba(255,255,255,0.06);
}
/* Card 5 — Purple/Violet (Employees / Misc) */
div[data-testid="column"]:nth-child(5) div[data-testid="metric-container"] {
    background: linear-gradient(135deg, #2d1a52 0%, #1a0f36 100%);
    border: 1px solid rgba(167,139,250,0.45);
    box-shadow: 0 4px 20px rgba(139,92,246,0.25), inset 0 1px 0 rgba(255,255,255,0.06);
}

/* KPI label (title above number) */
div[data-testid="metric-container"] label {
    color: #94a3b8 !important;
    font-size: 0.72rem !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.09em !important;
}
/* KPI main value */
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: #f1f5f9 !important;
    font-size: 1.85rem !important;
    font-weight: 800 !important;
    line-height: 1.1;
    letter-spacing: -0.02em;
}
/* KPI delta line */
div[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    font-size: 0.78rem !important;
    font-weight: 500 !important;
    opacity: 0.85;
}

/* ════════════════════════════════════
   PAGE HEADER BANNERS (per-page colours)
════════════════════════════════════ */
.page-header {
    border-radius: 12px;
    padding: 18px 24px;
    margin-bottom: 28px;
    position: relative;
    overflow: hidden;
}
.page-header::before {
    content: '';
    position: absolute;
    top: 0; right: 0; bottom: 0;
    width: 40%;
    background: radial-gradient(ellipse at right, rgba(255,255,255,0.04), transparent);
    pointer-events: none;
}
.page-header h2 {
    margin: 0;
    font-size: 1.4rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #f1f5f9;
    text-shadow: 0 1px 8px rgba(0,0,0,0.4);
}
.page-header p {
    margin: 5px 0 0 0;
    font-size: 0.83rem;
    font-weight: 400;
    opacity: 0.7;
    color: #cbd5e1;
}

/* Colour variants per page */
.header-blue   { background: linear-gradient(100deg, #0f2d5c 0%, #0a1e40 100%); border-left: 5px solid #3b82f6; box-shadow: 0 4px 20px rgba(59,130,246,0.2); }
.header-teal   { background: linear-gradient(100deg, #0a3535 0%, #062222 100%); border-left: 5px solid #14b8a6; box-shadow: 0 4px 20px rgba(20,184,166,0.2); }
.header-red    { background: linear-gradient(100deg, #3d1010 0%, #250a0a 100%); border-left: 5px solid #ef4444; box-shadow: 0 4px 20px rgba(239,68,68,0.2); }
.header-orange { background: linear-gradient(100deg, #3d2008 0%, #251204 100%); border-left: 5px solid #f97316; box-shadow: 0 4px 20px rgba(249,115,22,0.2); }
.header-purple { background: linear-gradient(100deg, #251540 0%, #160c28 100%); border-left: 5px solid #a855f7; box-shadow: 0 4px 20px rgba(168,85,247,0.2); }
.header-gold   { background: linear-gradient(100deg, #3a2906 0%, #221804 100%); border-left: 5px solid #f59e0b; box-shadow: 0 4px 20px rgba(245,158,11,0.2); }
.header-cyan   { background: linear-gradient(100deg, #062336 0%, #041520 100%); border-left: 5px solid #06b6d4; box-shadow: 0 4px 20px rgba(6,182,212,0.2); }

/* ════════════════════════════════════
   SECTION HEADINGS (h3 inside main)
════════════════════════════════════ */
.main h3 {
    color: #7dd3fc !important;
    font-weight: 700;
    font-size: 1rem;
    border-bottom: 1px solid rgba(100,200,255,0.15);
    padding-bottom: 6px;
    margin-top: 24px;
}
.main h4 { color: #94a3b8 !important; font-size: 0.9rem; font-weight: 600; }

/* ════════════════════════════════════
   INSIGHT CARDS (more vivid)
════════════════════════════════════ */
.insight-critical {
    background: linear-gradient(90deg, rgba(220,38,38,0.18) 0%, rgba(220,38,38,0.06) 100%);
    border-left: 4px solid #ef4444;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    box-shadow: 0 2px 8px rgba(239,68,68,0.15);
}
.insight-warning {
    background: linear-gradient(90deg, rgba(217,119,6,0.18) 0%, rgba(217,119,6,0.06) 100%);
    border-left: 4px solid #f59e0b;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    box-shadow: 0 2px 8px rgba(245,158,11,0.15);
}
.insight-info {
    background: linear-gradient(90deg, rgba(37,99,235,0.18) 0%, rgba(37,99,235,0.06) 100%);
    border-left: 4px solid #3b82f6;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    box-shadow: 0 2px 8px rgba(59,130,246,0.15);
}
.insight-success {
    background: linear-gradient(90deg, rgba(5,150,105,0.18) 0%, rgba(5,150,105,0.06) 100%);
    border-left: 4px solid #10b981;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
    box-shadow: 0 2px 8px rgba(16,185,129,0.15);
}
.insight-text {
    color: #e2e8f0 !important;
    font-size: 0.87rem;
    font-weight: 500;
    margin: 0;
    line-height: 1.55;
}
.insight-text strong { color: #f8fafc !important; font-weight: 700; }

/* ════════════════════════════════════
   DATAFRAME / TABLE styling
════════════════════════════════════ */
[data-testid="stDataFrame"] {
    border: 1px solid rgba(100,150,255,0.15);
    border-radius: 10px;
    overflow: hidden;
}

/* ════════════════════════════════════
   BUTTONS
════════════════════════════════════ */
.stDownloadButton > button {
    background: linear-gradient(90deg, #1d4ed8, #2563eb) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 8px 18px !important;
    transition: opacity 0.2s, transform 0.1s !important;
}
.stDownloadButton > button:hover {
    opacity: 0.85 !important;
    transform: translateY(-1px) !important;
}

/* ════════════════════════════════════
   RADIO / SELECT / MULTISELECT
════════════════════════════════════ */
.stRadio label { color: #94a3b8 !important; font-size: 0.85rem !important; }
.stRadio [data-checked="true"] label { color: #60a5fa !important; font-weight: 600 !important; }
.stSelectbox label, .stMultiselect label {
    color: #7dd3fc !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* ════════════════════════════════════
   DIVIDER
════════════════════════════════════ */
hr {
    border: none !important;
    height: 1px !important;
    background: linear-gradient(90deg, transparent, rgba(96,165,250,0.3), transparent) !important;
    margin: 16px 0 !important;
}

/* ════════════════════════════════════
   CAPTIONS & small text
════════════════════════════════════ */
.stCaption, [data-testid="stCaptionContainer"] p {
    color: #64748b !important;
    font-size: 0.78rem !important;
}

/* ════════════════════════════════════
   ALERT BADGES
════════════════════════════════════ */
.badge-red    { background: #ef4444; color: #fff; border-radius: 12px; padding: 2px 10px; font-size: 0.72rem; font-weight: 700; }
.badge-green  { background: #10b981; color: #fff; border-radius: 12px; padding: 2px 10px; font-size: 0.72rem; font-weight: 700; }
.badge-yellow { background: #f59e0b; color: #0d1b2a; border-radius: 12px; padding: 2px 10px; font-size: 0.72rem; font-weight: 700; }
.badge-blue   { background: #3b82f6; color: #fff; border-radius: 12px; padding: 2px 10px; font-size: 0.72rem; font-weight: 700; }

/* ════════════════════════════════════
   CHECKBOX
════════════════════════════════════ */
.stCheckbox label { color: #94a3b8 !important; font-size: 0.85rem !important; }

/* ════════════════════════════════════
   PLOTLY CHART container
════════════════════════════════════ */
[data-testid="stPlotlyChart"] {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(100,150,255,0.1);
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# HELPER: Coloured Page Header (pass css_class like "header-blue")
# ══════════════════════════════════════════════════════════════════════════════
def page_header(icon, title, subtitle="", css_class="header-blue"):
    st.markdown(f"""
    <div class="page-header {css_class}">
        <h2>{icon} {title}</h2>
        <p>{subtitle}</p>
    </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🏭 MFG Analytics")
    st.markdown("**Sonalika Tractors — Plant KPI**")
    st.markdown("---")

    page = st.radio("Navigation", [
        "🏠  Overview",
        "🏭  Production",
        "🔍  Defect Analysis",
        "⚙️  Machine Downtime",
        "📦  Inventory",
        "👥  Productivity",
        "🤖  Predictive Maintenance",
        "🏢  ERP Integration",
        "💡  Insights & Forecast",
    ], label_visibility="collapsed")

    st.markdown("---")
    st.markdown("### 📅 Date Range Filter")
    start_date = st.date_input("From", value=date(2025, 1, 1), min_value=date(2025, 1, 1), max_value=date(2025, 6, 30))
    end_date   = st.date_input("To",   value=date(2025, 6, 30), min_value=date(2025, 1, 1), max_value=date(2025, 6, 30))

    st.markdown("---")
    st.markdown("### ⚙️ Settings")
    show_raw = st.checkbox("Show raw data tables", value=False)

    st.markdown("---")
    st.caption("📡 Data: REST API (simulated)")
    st.caption("🗄️ DB: SQLite · Manufacturing KPI v1.0")
    st.caption("👩‍💻 Built with Python + Streamlit")


# ══════════════════════════════════════════════════════════════════════════════
# DATA LOADING (with DB init)
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_resource
def setup_database():
    init_db()
    return True

_ = setup_database()

simulate_api_fetch("all_datasets", show_status=False)
dfs = load_all_data(str(start_date), str(end_date))

# Push to SQLite (non-blocking, for DB demo)
try:
    load_to_db(dfs)
except Exception:
    pass   # DB errors should not crash the UI

prod_df = dfs["production"]
down_df = dfs["downtime"]
def_df  = dfs["defects"]
inv_df  = dfs["inventory"]
emp_df  = dfs["employees"]

# Pre-compute all KPIs
prod_kpis = get_production_kpis(prod_df)
def_kpis  = get_defect_kpis(def_df)
down_kpis = get_downtime_kpis(down_df)
inv_kpis  = get_inventory_kpis(inv_df)
emp_kpis  = get_employee_kpis(emp_df)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if "Overview" in page:
    page_header("🏠", "Manufacturing Overview Dashboard",
                "Real-time KPI snapshot · Sonalika Tractor Plant · 2025",
                "header-blue")

    # ── Top KPI Row ────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("🏭 Total Units Produced",
              f"{prod_kpis.get('total_produced',0):,}",
              f"{prod_kpis.get('achievement_pct',0):.1f}% of target")
    c2.metric("🎯 Target Achievement",
              f"{prod_kpis.get('achievement_pct',0):.1f}%",
              "vs 100% goal")
    c3.metric("🔴 Defect Rate",
              f"{def_kpis.get('overall_defect',0):.2f}%",
              f"Top: {def_kpis.get('top_defect_type','N/A')}")
    c4.metric("⚙️ Total Downtime",
              f"{down_kpis.get('total_downtime',0):.0f} hrs",
              f"Worst: {down_kpis.get('worst_machine_id','N/A')}")
    c5.metric("📦 Low Stock Alerts",
              f"{inv_kpis.get('low_stock_count',0)} items",
              f"of {inv_kpis.get('total_components',0)} components")

    st.markdown("---")

    # ── Summary Charts ─────────────────────────────────────────────────────
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.plotly_chart(line_chart_target_vs_actual(prod_df), use_container_width=True)
    with col_b:
        st.plotly_chart(gauge_chart_achievement(prod_kpis.get("achievement_pct", 0)),
                        use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        st.plotly_chart(pie_chart_defect_types(def_df), use_container_width=True)
    with col_d:
        st.plotly_chart(bar_chart_downtime_by_machine(down_df), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — PRODUCTION MONITORING
# ══════════════════════════════════════════════════════════════════════════════
elif "Production" in page:
    page_header("🏭", "Production Monitoring",
                "Daily · Weekly · Monthly output tracking with shift analysis",
                "header-teal")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Produced",    f"{prod_kpis.get('total_produced',0):,}")
    c2.metric("Total Target",      f"{prod_kpis.get('total_target',0):,}")
    c3.metric("Best Shift",        prod_kpis.get('best_shift','N/A'))
    c4.metric("Daily Average",     f"{prod_kpis.get('daily_avg',0):,} units")

    st.markdown("---")

    freq = st.radio("View by:", ["Daily", "Weekly", "Monthly"], horizontal=True)
    st.plotly_chart(bar_chart_production_trend(prod_df, freq), use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(line_chart_target_vs_actual(prod_df), use_container_width=True)
    with col2:
        st.plotly_chart(heatmap_shift_line(prod_df), use_container_width=True)

    # Shift filter
    st.markdown("### 📊 Shift-wise Analysis")
    shift_sel = st.multiselect("Select Shifts", ["Morning", "Afternoon", "Night"],
                                default=["Morning", "Afternoon", "Night"])
    filtered = prod_df[prod_df["shift"].isin(shift_sel)]
    shift_summary = filtered.groupby("shift")[["units_produced", "target_units"]].sum()
    shift_summary["Achievement %"] = (shift_summary["units_produced"] / shift_summary["target_units"] * 100).round(1)
    st.dataframe(shift_summary.style.format({"Achievement %": "{:.1f}%"}), use_container_width=True)

    if show_raw:
        st.markdown("#### Raw Production Data")
        st.dataframe(prod_df.head(200), use_container_width=True)

    # Download
    csv = prod_df.to_csv(index=False)
    st.download_button("⬇️ Download Production Data (CSV)", csv, "production_data.csv", "text/csv")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — DEFECT ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════
elif "Defect" in page:
    page_header("🔍", "Defect Analysis",
                "Quality control tracking · Defect trends · Root cause breakdown",
                "header-red")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall Defect Rate",   f"{def_kpis.get('overall_defect',0):.2f}%")
    c2.metric("Total Defective Units", f"{def_kpis.get('total_defective',0):,}")
    c3.metric("Top Defect Type",       def_kpis.get('top_defect_type','N/A'))
    c4.metric("Trend Direction",       def_kpis.get('trend_direction','stable'))

    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(line_chart_defect_trend(def_df), use_container_width=True)
    with col2:
        st.plotly_chart(pie_chart_defect_types(def_df), use_container_width=True)

    st.plotly_chart(bar_chart_defect_by_type(def_df), use_container_width=True)

    # Monthly defect table
    st.markdown("### 📅 Monthly Defect Summary")
    monthly_tbl = def_kpis.get("monthly_trend", pd.DataFrame())
    if not monthly_tbl.empty:
        st.dataframe(monthly_tbl.rename(columns={"month": "Month", "defect_pct": "Defect %"}),
                     use_container_width=True)

    if show_raw:
        st.dataframe(def_df.head(200), use_container_width=True)

    csv = def_df.to_csv(index=False)
    st.download_button("⬇️ Download Defect Data (CSV)", csv, "defect_data.csv", "text/csv")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — MACHINE DOWNTIME
# ══════════════════════════════════════════════════════════════════════════════
elif "Downtime" in page:
    page_header("⚙️", "Machine Downtime Analytics",
                "Failure tracking · Maintenance alerts · Downtime trends",
                "header-orange")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Downtime",    f"{down_kpis.get('total_downtime',0):.1f} hrs")
    c2.metric("Avg Daily Downtime",f"{down_kpis.get('avg_per_day',0):.1f} hrs")
    c3.metric("Worst Machine",     f"{down_kpis.get('worst_machine_id','N/A')} ({down_kpis.get('worst_hours',0):.0f} hrs)")
    c4.metric("Top Failure Cause", down_kpis.get('top_reason','N/A'))

    # ── Maintenance Alert Banner ────────────────────────────────────────────
    worst_id = down_kpis.get('worst_machine_id','')
    worst_nm = down_kpis.get('worst_machine_nm','')
    st.markdown(f"""
    <div class="insight-critical">
        <p class="insight-text">🔴 <strong>MAINTENANCE ALERT:</strong>
        Machine <strong>{worst_id} — {worst_nm}</strong> has the highest cumulative downtime.
        Schedule preventive maintenance immediately to avoid production loss.</p>
    </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.plotly_chart(bar_chart_downtime_by_machine(down_df), use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(line_chart_downtime_trend(down_df), use_container_width=True)
    with col2:
        st.plotly_chart(bar_chart_failure_frequency(down_df), use_container_width=True)

    st.plotly_chart(pie_chart_failure_reasons(down_df), use_container_width=True)

    if show_raw:
        st.dataframe(down_df.head(200), use_container_width=True)

    csv = down_df.to_csv(index=False)
    st.download_button("⬇️ Download Downtime Data (CSV)", csv, "downtime_data.csv", "text/csv")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — INVENTORY MANAGEMENT
# ══════════════════════════════════════════════════════════════════════════════
elif "Inventory" in page:
    page_header("📦", "Inventory Management",
                "Stock levels · Low-stock alerts · Consumption trends",
                "header-gold")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Components",   inv_kpis.get('total_components', 0))
    c2.metric("Low Stock Alerts",   f"{inv_kpis.get('low_stock_count',0)} items",
              delta_color="inverse")
    c3.metric("Warehouse Utilization", f"{inv_kpis.get('utilization_pct',0):.1f}%")
    c4.metric("Highest Consumption", inv_kpis.get('top_consumer','N/A'))

    # Low stock alerts
    low_items = inv_kpis.get('low_stock_items', [])
    if low_items:
        st.markdown("### 🚨 Low Stock Alerts")
        for item in low_items:
            st.markdown(f"""
            <div class="insight-critical">
                <p class="insight-text">📦 <strong>{item}</strong> is below reorder point — replenishment required.</p>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.plotly_chart(bar_chart_low_stock(inv_df), use_container_width=True)

    # Component selector for area chart
    all_comps = sorted(inv_df["component"].unique())
    sel_comp  = st.selectbox("View stock trend for component:", ["All Components"] + all_comps)
    comp_arg  = None if sel_comp == "All Components" else sel_comp
    st.plotly_chart(area_chart_inventory(inv_df, comp_arg), use_container_width=True)

    if show_raw:
        st.dataframe(inv_df.head(200), use_container_width=True)

    csv = inv_df.to_csv(index=False)
    st.download_button("⬇️ Download Inventory Data (CSV)", csv, "inventory_data.csv", "text/csv")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 6 — EMPLOYEE PRODUCTIVITY
# ══════════════════════════════════════════════════════════════════════════════
elif "Productivity" in page:
    page_header("👥", "Employee Productivity Tracking",
                "Team performance · Shift efficiency · Individual output",
                "header-purple")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Employees",    emp_kpis.get('total_employees', 0))
    c2.metric("Avg Units / Employee", f"{emp_kpis.get('avg_units_per_emp',0):.1f}")
    c3.metric("Best Team",          emp_kpis.get('best_team','N/A'))
    c4.metric("Best Shift (Eff.)",  emp_kpis.get('best_shift','N/A'))

    st.markdown("---")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(bar_chart_team_performance(emp_df), use_container_width=True)
    with col2:
        st.plotly_chart(scatter_employee_efficiency(emp_df), use_container_width=True)

    st.plotly_chart(line_chart_productivity_trend(emp_df), use_container_width=True)

    # Team ranking table
    st.markdown("### 🏆 Team Performance Rankings")
    team_rank = emp_df.groupby("team").agg(
        Total_Units   = ("units_produced", "sum"),
        Avg_Units_Day = ("units_produced", "mean"),
        Avg_Hrs_Worked = ("hours_worked",  "mean"),
        Efficiency     = ("units_per_hour", "mean"),
    ).round(2).sort_values("Total_Units", ascending=False).reset_index()
    team_rank.index = ["🥇","🥈","🥉","4️⃣"][:len(team_rank)]
    st.dataframe(team_rank, use_container_width=True)

    if show_raw:
        st.dataframe(emp_df.head(200), use_container_width=True)

    csv = emp_df.to_csv(index=False)
    st.download_button("⬇️ Download Productivity Data (CSV)", csv, "productivity_data.csv", "text/csv")




# ══════════════════════════════════════════════════════════════════════════════
# PAGE 7 — PREDICTIVE MAINTENANCE  (AI/ML Module)
# ══════════════════════════════════════════════════════════════════════════════
elif "Predictive" in page:
    page_header("🤖", "Predictive Maintenance — AI Failure Detection",
                "RandomForest ML · Sensor-based failure probability · Real-time risk scoring",
                "header-red")

    with st.spinner("🧠 Running AI prediction model on sensor data..."):
        ml = run_maintenance_pipeline(force_retrain=False)

    preds      = ml["predictions"]
    risk_trend = ml["risk_trend"]
    metrics    = ml["metrics"]
    sensor_df  = ml["sensor_df"]
    feat_imp   = metrics.get("feature_importance", {})

    critical_count = len(preds[preds["failure_probability"] >= 70])
    high_count     = len(preds[(preds["failure_probability"] >= 45) & (preds["failure_probability"] < 70)])
    avg_risk       = round(preds["failure_probability"].mean(), 1)
    worst_machine  = preds.iloc[0]["machine_id"] if not preds.empty else "N/A"
    worst_prob     = preds.iloc[0]["failure_probability"] if not preds.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🔴 Critical Risk Machines", f"{critical_count}", "Immediate action required")
    c2.metric("🟠 High Risk Machines",     f"{high_count}",     "Schedule maintenance soon")
    c3.metric("⚠️ Avg Fleet Risk",         f"{avg_risk}%",      "Across all 10 machines")
    c4.metric("🏭 Highest Risk Machine",   worst_machine,       f"{worst_prob:.1f}% failure prob")

    st.markdown("---")

    if not preds.empty:
        worst_row = preds.iloc[0]
        risk_lbl  = worst_row["risk_label"]
        css_cls   = {"CRITICAL": "insight-critical", "HIGH": "insight-warning",
                     "MODERATE": "insight-info", "LOW": "insight-success"}.get(risk_lbl, "insight-info")
        action    = ("Schedule emergency maintenance before next shift." if risk_lbl == "CRITICAL"
                     else "Plan maintenance within 48 hours." if risk_lbl == "HIGH"
                     else "Monitor sensor readings closely.")
        st.markdown(f"""
        <div class="{css_cls}">
            <p class="insight-text">🤖 <strong>AI PREDICTION:</strong>
            Machine <strong>{worst_row["machine_id"]} — {worst_row["machine_name"]}</strong>
            has a <strong>{worst_row["failure_probability"]:.1f}%</strong> failure probability.
            Risk: <strong>{risk_lbl}</strong>. {action}</p>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.plotly_chart(bar_chart_failure_risk(preds), use_container_width=True)

    st.markdown("### 🎯 Top 5 At-Risk Machines — Risk Gauges")
    top5       = preds.head(5)
    gauge_cols = st.columns(5)
    for i, (_, row) in enumerate(top5.iterrows()):
        with gauge_cols[i]:
            st.plotly_chart(
                gauge_chart_machine_risk(row["machine_id"], row["machine_name"], row["failure_probability"]),
                use_container_width=True,
            )

    st.markdown("---")
    st.markdown("### 📈 Risk Trend — 7-Day Rolling Probability")
    all_mids    = sorted(risk_trend["machine_id"].unique().tolist())
    sel_machines = st.multiselect("Select machines to compare:", all_mids, default=all_mids[:5])
    st.plotly_chart(line_chart_risk_trend(risk_trend, sel_machines), use_container_width=True)

    st.markdown("---")
    col1, col2 = st.columns([3, 2])
    with col1:
        st.markdown("### 🔬 Sensor History (Drill-Down)")
        sel_machine = st.selectbox("Select machine:", all_mids, index=0)
        st.plotly_chart(line_chart_sensor_history(sensor_df, sel_machine), use_container_width=True)
    with col2:
        st.markdown("### 🧠 What Drives Failure?")
        st.plotly_chart(bar_chart_feature_importance(feat_imp), use_container_width=True)
        st.markdown("#### 📊 Model Performance (RandomForest)")
        mc1, mc2 = st.columns(2)
        mc1.metric("AUC-ROC",  metrics.get("auc", "N/A"))
        mc2.metric("Accuracy", f"{float(metrics.get('accuracy', 0))*100:.1f}%")
        mc1.metric("Precision", metrics.get("precision", "N/A"))
        mc2.metric("Recall",    metrics.get("recall", "N/A"))

    st.markdown("---")
    st.markdown("### 📋 Full Risk Prediction Table")
    display_df = preds[["machine_id","machine_name","temperature_c","vibration_mms",
                         "runtime_hours","previous_failures","failure_probability","risk_label"]].copy()
    display_df.columns = ["Machine ID","Name","Temp (°C)","Vibration (mm/s)",
                           "Runtime (hrs)","Prev Failures","Failure Prob %","Risk Level"]
    st.dataframe(display_df.style.format({"Failure Prob %": "{:.1f}%","Temp (°C)": "{:.1f}",
                                           "Vibration (mm/s)": "{:.2f}","Runtime (hrs)": "{:.1f}"}),
                 use_container_width=True)
    csv = display_df.to_csv(index=False)
    st.download_button("⬇️ Download Predictions (CSV)", csv, "failure_predictions.csv", "text/csv")

    st.markdown("""
    <div class="insight-info" style="margin-top:16px">
        <p class="insight-text">🔬 <strong>Model Details:</strong>
        RandomForestClassifier (150 estimators, max_depth=8, balanced class weights).
        Trained on 6 months of sensor data. Features: Temperature, Vibration, Runtime Hours,
        Historical Failures. Predictions use a 3-day rolling average of sensor readings.</p>
    </div>""", unsafe_allow_html=True)



# ══════════════════════════════════════════════════════════════════════════════
# PAGE 8 — ERP / SAP INTEGRATION
# ══════════════════════════════════════════════════════════════════════════════
elif "ERP" in page:
    page_header("🏢", "ERP / SAP Integration — Analytics Pipeline",
                "SAP PP · MM · PM modules · ERP-compatible analytics pipeline",
                "header-teal")

    with st.spinner("🔄 Running ERP data pipeline (Extract → Validate → Transform → Load)..."):
        erp = run_erp_pipeline(dashboard_prod_df=prod_df)

    sap_prod = erp.get("sap_production", pd.DataFrame())
    sap_mat  = erp.get("sap_materials",  pd.DataFrame())
    sap_eq   = erp.get("sap_equipment",  pd.DataFrame())
    recon    = erp.get("reconciliation", {})
    prod_val = erp.get("production_validation", {})
    mat_val  = erp.get("materials_validation",  {})
    eq_val   = erp.get("equipment_validation",  {})

    # ── Top KPI Cards ──────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📦 SAP Production Orders",  len(erp.get("sap_production_raw", [])),   "PP Module")
    c2.metric("🔩 SAP Material Records",   len(erp.get("sap_materials_raw", [])),    "MM Module")
    c3.metric("⚙️ SAP PM Notifications",  len(erp.get("sap_equipment_raw", [])),    "PM Module")
    c4.metric("🔁 Reconciliation Status",  recon.get("status", "N/A"),               f"Var: {recon.get('variance_pct', 0):.1f}%")

    st.markdown("---")

    # ── ERP Pipeline Status ────────────────────────────────────────────────
    st.markdown("### 🔄 ERP Integration Pipeline Status")
    st.caption("SAP → Extract → Validate → Transform → Load → Analytics")

    steps = erp.get("pipeline_steps", [])
    step_cols = st.columns(len(steps))
    for col, step in zip(step_cols, steps):
        with col:
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#0f4a4a,#052e2e);border:1px solid rgba(20,184,166,0.4);
                border-radius:10px;padding:14px 12px;text-align:center;min-height:90px">
                <p style="color:#7dd3fc;font-size:0.75rem;font-weight:700;margin:0 0 6px">{step['step']}</p>
                <p style="color:#10b981;font-size:0.85rem;font-weight:600;margin:0 0 4px">{step['status']}</p>
                <p style="color:#64748b;font-size:0.7rem;margin:0">{step['detail']}</p>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # ── Schema Validation Report ───────────────────────────────────────────
    st.markdown("### ✅ SAP Schema Validation")
    vcol1, vcol2, vcol3 = st.columns(3)

    for col, val, module_name in [
        (vcol1, prod_val, "PP — Production"),
        (vcol2, mat_val,  "MM — Materials"),
        (vcol3, eq_val,   "PM — Equipment"),
    ]:
        with col:
            status_color = "#10b981" if val.get("status") == "PASS" else "#ef4444"
            missing = val.get("missing_fields", [])
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#0f2d5c,#0a1e40);
                border:1px solid rgba(59,130,246,0.35);border-radius:10px;padding:16px">
                <p style="color:#7dd3fc;font-size:0.8rem;font-weight:700;margin:0 0 8px">SAP {module_name}</p>
                <p style="color:{status_color};font-size:1.1rem;font-weight:800;margin:0 0 6px">
                    {val.get('status','N/A')} {'✅' if val.get('status')=='PASS' else '❌'}</p>
                <p style="color:#94a3b8;font-size:0.75rem;margin:0">Rows: {val.get('total_rows',0)}</p>
                <p style="color:#94a3b8;font-size:0.75rem;margin:0">Plants: {val.get('unique_plants',0)}</p>
                <p style="color:#94a3b8;font-size:0.75rem;margin:0">
                    Missing fields: {", ".join(missing) if missing else "None"}</p>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # ── Reconciliation Report ──────────────────────────────────────────────
    st.markdown("### 🔁 Production Reconciliation: SAP vs Dashboard")
    st.caption("Compares SAP goods receipt quantities with dashboard production totals.")

    rc1, rc2, rc3, rc4 = st.columns(4)
    rc1.metric("SAP Reported Output",   f"{recon.get('sap_total', 0):,} units",  "From WEMNG field")
    rc2.metric("Dashboard Total",        f"{recon.get('dashboard_total', 0):,} units", "From production.csv")
    rc3.metric("Variance (units)",       f"{recon.get('variance', 0):+,}",        "SAP − Dashboard")
    rc4.metric("Variance %",             f"{recon.get('variance_pct', 0):.2f}%",  recon.get("status", ""))

    st.markdown("---")

    # ── Tabbed Raw Data Explorer ───────────────────────────────────────────
    st.markdown("### 📂 SAP Export Data Explorer")
    tab1, tab2, tab3 = st.tabs(["📋 PP — Production Orders", "🔩 MM — Materials", "⚙️ PM — Equipment"])

    with tab1:
        st.caption("SAP PP Module: sap_export_production.csv — Production order fields (AUFNR, MATNR, GAMNG, WEMNG, etc.)")
        if not sap_prod.empty:
            display_cols = ["order_number", "material", "plant", "work_center",
                            "target_units", "units_produced", "achievement_pct",
                            "shift", "date", "order_type_desc"]
            display_cols = [c for c in display_cols if c in sap_prod.columns]
            st.dataframe(sap_prod[display_cols].head(50).style.format(
                {"achievement_pct": "{:.1f}%"}), use_container_width=True)
            csv = sap_prod.to_csv(index=False)
            st.download_button("⬇️ Download PP Export (CSV)", csv, "sap_export_production.csv", "text/csv")

    with tab2:
        st.caption("SAP MM Module: sap_export_materials.csv — Inventory fields (MATNR, LGORT, LABST, MENGE, etc.)")
        if not sap_mat.empty:
            display_cols = ["component", "material_num", "storage_loc", "stock_level",
                            "reorder_point", "unit", "low_stock", "date"]
            display_cols = [c for c in display_cols if c in sap_mat.columns]
            st.dataframe(sap_mat[display_cols].head(50), use_container_width=True)
            csv = sap_mat.to_csv(index=False)
            st.download_button("⬇️ Download MM Export (CSV)", csv, "sap_export_materials.csv", "text/csv")

    with tab3:
        st.caption("SAP PM Module: sap_export_equipment.csv — Maintenance notifications (QMNUM, EQUNR, MZEIT, PRIOK, etc.)")
        if not sap_eq.empty:
            display_cols = ["notif_number", "equipment_num", "machine_id", "machine_name",
                            "downtime_hours", "priority", "activity_type", "date"]
            display_cols = [c for c in display_cols if c in sap_eq.columns]
            st.dataframe(sap_eq[display_cols].head(50), use_container_width=True)
            csv = sap_eq.to_csv(index=False)
            st.download_button("⬇️ Download PM Export (CSV)", csv, "sap_export_equipment.csv", "text/csv")

    st.markdown("---")

    # ── SAP Field Glossary ─────────────────────────────────────────────────
    with st.expander("📖 SAP Field Glossary — What do these field names mean?"):
        from erp_connector import SAP_FIELD_GLOSSARY
        gloss_df = pd.DataFrame(list(SAP_FIELD_GLOSSARY.items()), columns=["SAP Field", "Description"])
        st.dataframe(gloss_df, use_container_width=True, hide_index=True)

    # ── Strategic Note ─────────────────────────────────────────────────────
    st.markdown("""
    <div class="insight-info" style="margin-top:16px">
        <p class="insight-text">🏢 <strong>ERP-Compatible Analytics Pipeline:</strong>
        This module simulates a production-grade SAP data integration. In a real deployment,
        this pipeline would connect to SAP via RFC/BAPI calls or scheduled ABAP report exports.
        The ETL pipeline (Extract → Validate → Transform → Load → Reconcile) mirrors
        real-world manufacturing BI implementations used by companies like
        <strong>Sonalika, Mahindra Tractors, TAFE, and Escorts</strong>.</p>
    </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 9 — INSIGHTS & FORECAST
# ══════════════════════════════════════════════════════════════════════════════
elif "Insights" in page:
    page_header("💡", "Business Insights & Production Forecast",
                "AI-generated insights · 30-day production forecast",
                "header-cyan")

    st.markdown("### 🤖 Auto-Generated Business Insights")
    st.caption("Insights are computed dynamically from current data within the selected date range.")

    insights = generate_insights(dfs)

    for ins in insights:
        css_class = f"insight-{ins['level']}"
        st.markdown(f"""
        <div class="{css_class}">
            <p class="insight-text">{ins['icon']}  {ins['message']}</p>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📈 30-Day Production Forecast")
    st.caption("Forecast computed using linear regression on historical daily production data.")

    forecast_df = forecast_production(prod_df, days_ahead=30)
    st.plotly_chart(line_chart_forecast(prod_df, forecast_df), use_container_width=True)

    if not forecast_df.empty:
        col1, col2, col3 = st.columns(3)
        col1.metric("Forecast Start Date", str(forecast_df["date"].iloc[0].date()))
        col2.metric("Predicted Day-30 Output", f"{int(forecast_df['predicted'].iloc[-1]):,}")
        col3.metric("Forecast Range", f"{int(forecast_df['lower'].mean()):,} – {int(forecast_df['upper'].mean()):,}")

        st.markdown("#### 📋 Forecast Table (Next 30 Days)")
        st.dataframe(forecast_df.rename(columns={
            "date": "Date", "predicted": "Predicted Units",
            "upper": "Upper Bound", "lower": "Lower Bound"
        }).head(30), use_container_width=True)

        csv = forecast_df.to_csv(index=False)
        st.download_button("⬇️ Download Forecast (CSV)", csv, "forecast.csv", "text/csv")
