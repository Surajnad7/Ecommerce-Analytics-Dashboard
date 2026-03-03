# 📊 E-Commerce Revenue & Customer Analytics Dashboard

> **Senior Data Analyst Portfolio Project** — End-to-end SQL analytics + interactive BI dashboard analyzing 3 years of e-commerce data across 5,000 customers, 75 products, and ~108K transactions totaling $68M+ in revenue.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit)
![Plotly](https://img.shields.io/badge/Charts-Plotly-3F4F75?logo=plotly)
![Docker](https://img.shields.io/badge/Deploy-Docker-2496ED?logo=docker)

---

## 🎯 Business Problem

An e-commerce company needs to understand:
- **Where is revenue coming from** — and where is it trending?
- **Who are our most valuable customers** — and who are we losing?
- **Which products drive profit** — and which are dead weight?
- **Where does the purchase funnel leak** — and how much is it costing us?

This project answers all four with **production-grade SQL**, **statistical segmentation**, and an **interactive Streamlit dashboard**.

---

## 🏗️ Architecture

```
Ecommerce-Analytics-Dashboard/
│
├── data/
│   ├── generate_data.py         # Synthetic data generator (5K customers, 75 products, 108K orders)
│   └── ecommerce.db             # SQLite database (auto-generated, ~100MB)
│
├── sql/
│   ├── 01_schema.sql            # Relational schema & indexes
│   ├── 02_revenue_analysis.sql  # MoM/YoY growth, running totals, rolling averages
│   ├── 03_customer_segmentation.sql  # RFM, cohort retention, CLV, churn
│   ├── 04_product_analytics.sql # Top products, Pareto, affinity, margins
│   └── 05_executive_kpis.sql    # KPI cards, funnel, anomaly detection
│
├── src/
│   ├── dashboard.py             # 4-page Streamlit dashboard
│   └── sql_runner.py            # SQL file parser & executor
│
├── tests/
│   └── test_queries.py          # 15+ pytest tests for data & query validation
│
├── outputs/reports/
│   └── executive_summary.md     # Business findings & recommendations
│
├── Dockerfile                   # One-command deployment
├── requirements.txt
└── README.md
```

---

## 📈 Dashboard Pages

### Page 1: Executive Overview
- **KPI Cards** — Revenue, Orders, Customers, AOV
- **Revenue Trend** — Monthly line chart with area fill
- **Conversion Funnel** — Page View → Purchase (5-step)
- **Order Status** — Donut chart of completion rates

### Page 2: Revenue Deep Dive
- **MoM & YoY Growth** — Dual-axis bar + line chart
- **Channel Revenue** — Horizontal bar by acquisition source
- **Geographic Revenue** — Top 10 states
- **Discount Effectiveness** — Revenue by discount tier

### Page 3: Customer Analytics
- **RFM Segmentation** — 7 behavioral segments with bar + treemap
- **Cohort Retention Heatmap** — Monthly cohorts over 12 months
- **CLV by Channel** — Lifetime value comparison
- **Churn Status** — Active / Warm / Cooling / Churned breakdown

### Page 4: Product Performance
- **Category Revenue & Margins** — Bar + scatter plot
- **Top 15 Products** — Horizontal bar with category colors
- **Category Trends** — Multi-line time series

---

## 🧠 SQL Skills Demonstrated

| Technique | Where Used |
|-----------|-----------|
| **Window Functions** (LAG, LEAD, NTILE, ROW_NUMBER, RANK, DENSE_RANK) | Revenue growth, RFM scoring, Pareto analysis |
| **Running Totals & Moving Averages** (SUM/AVG OVER ROWS) | Cumulative revenue, 3-month rolling average |
| **Multi-level CTEs** | RFM segmentation (4 CTEs deep), cohort retention |
| **Self-Joins** | Product affinity / co-purchase analysis |
| **Correlated Subqueries** | Revenue share calculations |
| **CASE Expressions** | Customer segments, discount tiers, churn classification |
| **NTILE Quintiles** | RFM R/F/M scoring |
| **Date Arithmetic** | YoY comparisons, cohort month calculation, recency |
| **UNION ALL** | KPI summary card queries |
| **Funnel Analysis** | 5-step conversion with step-over-step % |
| **Anomaly Detection** | Trailing 14-day average with flag |
| **Pareto (80/20)** | Cumulative revenue % with classification |

---

## 🚀 Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/YOUR_USERNAME/Ecommerce-Analytics-Dashboard.git
cd Ecommerce-Analytics-Dashboard
pip install -r requirements.txt
```

### 2. Generate Data
```bash
python data/generate_data.py
```
This creates `data/ecommerce.db` with 5 tables and ~490K total records (108K orders, 226K line items, 151K web events).

### 3. Run the Dashboard
```bash
streamlit run src/dashboard.py
```
Open http://localhost:8501 in your browser.

### 4. Run SQL Queries Standalone
```bash
python src/sql_runner.py
```

### 5. Run Tests
```bash
pytest tests/test_queries.py -v
```

### Docker (One Command)
```bash
docker build -t ecommerce-dashboard .
docker run -p 8501:8501 ecommerce-dashboard
```

---

## 🔍 Key Business Findings

1. **Q4 Revenue Spike** — Nov–Dec revenue is ~80% higher than average, driven by holiday purchasing
2. **Top 15% of customers = ~40% of revenue** — Champions segment identified via RFM
3. **Organic Search & Email** deliver the highest CLV customers at lowest CAC
4. **Pareto confirmed** — ~20% of products generate ~80% of revenue
5. **Checkout funnel leaks 67%** at the final step — abandoned cart recovery could drive significant lift
6. **Clothing has the highest margins** (45–70%) while Electronics drives the most volume

See the full [Executive Summary](outputs/reports/executive_summary.md) for strategic recommendations.

---

## 🧪 Testing

15+ automated tests validate:
- **Data integrity** — referential integrity, valid ranges, no orphan records
- **Query correctness** — monotonic running totals, 100% month-0 retention, Pareto reaches 100%
- **Business logic** — funnel steps decrease, channels sum to total, statuses are valid

```
$ pytest tests/test_queries.py -v
tests/test_queries.py::TestDataIntegrity::test_customers_count         PASSED
tests/test_queries.py::TestDataIntegrity::test_no_orphan_orders        PASSED
tests/test_queries.py::TestRevenueQueries::test_running_total_monotonic PASSED
tests/test_queries.py::TestCustomerSegmentation::test_cohort_retention  PASSED
tests/test_queries.py::TestFunnel::test_funnel_decreasing              PASSED
...
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Database | SQLite (portable, zero-config) |
| SQL | Window functions, CTEs, self-joins, correlated subqueries |
| Backend | Python 3.11, pandas |
| Visualization | Plotly (interactive charts) |
| Dashboard | Streamlit (4-page app with sidebar filters) |
| Testing | pytest (15+ tests) |
| Deployment | Docker |

---

## 📄 License

MIT License — feel free to use this as a template for your own portfolio.

---

*Built as a portfolio project demonstrating senior-level SQL analytics, business intelligence, and data storytelling.*
