# 🏭 Manufacturing KPI Analytics Dashboard

> A professional, interactive analytics dashboard simulating real-world tractor manufacturing plant operations — built with Python, Streamlit, and Plotly.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32%2B-red?logo=streamlit)
![Plotly](https://img.shields.io/badge/Plotly-5.18%2B-purple?logo=plotly)
![Pandas](https://img.shields.io/badge/Pandas-2.0%2B-green?logo=pandas)
![SQLite](https://img.shields.io/badge/Database-SQLite-orange?logo=sqlite)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

---

## 📌 Project Overview

This project simulates a **Manufacturing KPI (Key Performance Indicator) Analytics Dashboard** for a tractor manufacturing plant (inspired by companies like Sonalika Tractors). It ingests realistic simulated datasets, processes them using Pandas and NumPy, stores them in SQLite, and visualizes them through a multi-page Streamlit web application with interactive Plotly charts.

Built as a **portfolio project** demonstrating skills in:
- Data engineering & cleaning pipelines
- SQL database integration
- REST API simulation
- Interactive data visualization
- KPI reporting & business insights

---

## ✨ Features

| Module | Description |
|---|---|
| 🏠 **Overview Dashboard** | KPI cards, production summary, gauge chart |
| 🏭 **Production Monitoring** | Daily/Weekly/Monthly trends, target vs actual, shift heatmap |
| 🔍 **Defect Analysis** | Defect rate trends, type breakdown, quality insights |
| ⚙️ **Machine Downtime** | Downtime per machine, failure reasons, maintenance alerts |
| 📦 **Inventory Management** | Stock levels, low-stock alerts, consumption trends |
| 👥 **Employee Productivity** | Team rankings, shift efficiency, scatter analysis |
| 💡 **Business Insights & Forecast** | Auto-generated insights + 30-day production forecast |

**Additional capabilities:**
- 📅 Global date range filter affecting all charts
- ⬇️ CSV download on every module page
- 🗄️ SQLite database integration (auto-created on first run)
- 📡 REST API simulation (shows how real API fetching would work)
- 📈 Production forecasting using linear regression (NumPy)

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core language |
| Streamlit | Web app framework |
| Pandas | Data processing & cleaning |
| NumPy | Numerical computation & forecasting |
| Plotly | Interactive charts |
| SQLite | Local database storage |
| CSV | Dataset ingestion |

---

## 📁 Project Structure

```
manufacturing-kpi-dashboard/
├── app.py                  # Main Streamlit application
├── database.py             # SQLite setup and queries
├── analytics.py            # KPI calculation & insight generation
├── data_loader.py          # CSV ingestion & data cleaning pipeline
├── charts.py               # All Plotly visualization functions
├── generate_data.py        # Script to generate synthetic datasets
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── data/
│   ├── production.csv          # Production line data (6 months)
│   ├── downtime.csv            # Machine failure records
│   ├── defects.csv             # Batch-level defect data
│   ├── inventory.csv           # Component stock levels
│   └── employee_productivity.csv  # Employee output data
└── manufacturing_kpi.db    # Auto-generated SQLite database
```

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.10 or higher
- pip

### Steps

**1. Clone the repository**
```bash
git clone https://github.com/your-username/manufacturing-kpi-dashboard.git
cd manufacturing-kpi-dashboard
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Generate datasets**
```bash
python generate_data.py
```

**4. Run the dashboard**
```bash
streamlit run app.py
```

The app will open at `http://localhost:8501` 🎉

---

## 📊 Dataset Details

All datasets are synthetically generated to simulate 6 months (Jan–Jun 2025) of tractor plant operations:

| Dataset | Rows (approx.) | Key Fields |
|---|---|---|
| `production.csv` | ~2,170 | date, shift, line_id, target_units, units_produced |
| `downtime.csv` | ~900 | date, machine_id, downtime_hours, failure_reason |
| `defects.csv` | ~900 | date, batch_id, defect_type, defective_units |
| `inventory.csv` | ~1,450 | date, component, stock_level, reorder_point |
| `employee_productivity.csv` | ~32,000 | date, employee_id, team, shift, units_produced |

---

## 💡 Business Insights (Sample)

The dashboard auto-generates insights such as:
- *"Machine M-204 (Frame Jig Welder) shows highest downtime — immediate maintenance recommended."*
- *"Defect rate trend is rising ⚠️ — high production load periods correlate with increased defects."*
- *"Team 'Alpha' leads productivity rankings. Document their workflow as a best practice."*
- *"Bolt & Fasteners and Engine Block are below reorder point — place purchase orders immediately."*

---

## 🔮 Future Improvements

- [ ] Real-time data streaming with WebSocket or MQTT
- [ ] ML-based anomaly detection for machine downtime
- [ ] OEE (Overall Equipment Effectiveness) calculation
- [ ] Role-based access (Manager vs Operator views)
- [ ] PDF report export
- [ ] Integration with real ERP/MES systems (SAP, Odoo)
- [ ] Email/Slack alert notifications for critical KPIs
- [ ] Deployment on Streamlit Cloud or AWS

---

## 👩‍💻 About This Project

This dashboard was developed as a **portfolio project** for a 2nd-year Computer Science student targeting:
- Data Analyst Internships
- Python Developer Internships
- Manufacturing Analytics roles

**Skills demonstrated:** Data engineering, SQL, REST API concepts, data visualization, KPI analytics, Python OOP.

---

## 📄 License

MIT License — free to use and modify for educational and personal projects.
