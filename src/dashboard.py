"""
E-Commerce Analytics Dashboard
===============================
Interactive Streamlit dashboard with 4 pages:
  1. Executive Overview  – KPIs, revenue trend, funnel
  2. Revenue Deep Dive   – MoM/YoY, channels, geography
  3. Customer Analytics   – RFM segments, cohort retention, CLV
  4. Product Performance  – Top products, category mix, Pareto
"""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── Config ─────────────────────────────────────────────────────
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ecommerce.db"

st.set_page_config(
    page_title="E-Commerce Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

COLORS = {
    "primary": "#4361EE",
    "secondary": "#3A0CA3",
    "accent": "#F72585",
    "success": "#06D6A0",
    "warning": "#FFD166",
    "danger": "#EF476F",
    "bg": "#0E1117",
    "card": "#1E2130",
}

CATEGORY_COLORS = {
    "Electronics": "#4361EE",
    "Clothing": "#F72585",
    "Home & Kitchen": "#06D6A0",
    "Books": "#FFD166",
    "Sports & Outdoors": "#7209B7",
}


# ── Database Helpers ───────────────────────────────────────────
@st.cache_resource
def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


@st.cache_data(ttl=600)
def query(sql: str) -> pd.DataFrame:
    return pd.read_sql_query(sql, get_conn())


# ── Sidebar ────────────────────────────────────────────────────
def render_sidebar():
    st.sidebar.title("📊 E-Commerce Analytics")
    st.sidebar.markdown("---")

    page = st.sidebar.radio(
        "Navigate",
        ["Executive Overview", "Revenue Deep Dive",
         "Customer Analytics", "Product Performance"],
        index=0,
    )

    st.sidebar.markdown("---")

    # Date range filter
    years = query("SELECT DISTINCT STRFTIME('%Y', order_date) AS yr FROM orders ORDER BY yr")
    selected_years = st.sidebar.multiselect(
        "Filter Years", years["yr"].tolist(), default=years["yr"].tolist()
    )

    # Status filter
    statuses = query("SELECT DISTINCT status FROM orders ORDER BY status")
    selected_status = st.sidebar.multiselect(
        "Order Status",
        statuses["status"].tolist(),
        default=["completed"],
    )

    st.sidebar.markdown("---")
    st.sidebar.caption("Built with Streamlit · SQLite · Plotly")

    return page, selected_years, selected_status


def year_filter_clause(years: list[str], status: list[str]) -> str:
    yr = ",".join(f"'{y}'" for y in years)
    st_ = ",".join(f"'{s}'" for s in status)
    return (
        f"STRFTIME('%Y', order_date) IN ({yr}) "
        f"AND status IN ({st_})"
    )


# ── KPI Card Helper ───────────────────────────────────────────
def kpi_card(label: str, value: str, delta: str = "", delta_color: str = "normal"):
    st.metric(label=label, value=value, delta=delta if delta else None,
              delta_color=delta_color)


# ════════════════════════════════════════════════════════════════
#   PAGE 1  ·  EXECUTIVE OVERVIEW
# ════════════════════════════════════════════════════════════════
def page_executive(filt: str):
    st.title("📈 Executive Overview")
    st.markdown("High-level KPIs and trends across the business.")

    # ── KPI Row ──
    kpis = query(f"""
        SELECT
            ROUND(SUM(total_amount), 0)          AS revenue,
            COUNT(DISTINCT order_id)              AS orders,
            COUNT(DISTINCT customer_id)           AS customers,
            ROUND(AVG(total_amount), 2)           AS aov
        FROM orders WHERE {filt}
    """)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Total Revenue", f"${kpis['revenue'].iloc[0]:,.0f}")
    with c2:
        kpi_card("Total Orders", f"{kpis['orders'].iloc[0]:,}")
    with c3:
        kpi_card("Unique Customers", f"{kpis['customers'].iloc[0]:,}")
    with c4:
        kpi_card("Avg Order Value", f"${kpis['aov'].iloc[0]:,.2f}")

    st.markdown("---")

    # ── Revenue Trend ──
    rev_trend = query(f"""
        SELECT
            STRFTIME('%Y-%m', order_date) AS month,
            ROUND(SUM(total_amount), 2)   AS revenue,
            COUNT(DISTINCT order_id)      AS orders
        FROM orders WHERE {filt}
        GROUP BY 1 ORDER BY 1
    """)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=rev_trend["month"], y=rev_trend["revenue"],
        mode="lines+markers", name="Revenue",
        line=dict(color=COLORS["primary"], width=2),
        fill="tozeroy", fillcolor="rgba(67,97,238,0.1)",
    ))
    fig.update_layout(
        title="Monthly Revenue Trend",
        xaxis_title="Month", yaxis_title="Revenue ($)",
        template="plotly_dark", height=400,
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Two-column section ──
    col1, col2 = st.columns(2)

    with col1:
        # Conversion Funnel
        funnel = query("""
            SELECT
                event_type,
                COUNT(DISTINCT session_id) AS sessions,
                CASE event_type
                    WHEN 'page_view'       THEN 1
                    WHEN 'product_view'    THEN 2
                    WHEN 'add_to_cart'     THEN 3
                    WHEN 'begin_checkout'  THEN 4
                    WHEN 'purchase'        THEN 5
                END AS step_order
            FROM web_events GROUP BY event_type
            ORDER BY step_order
        """)

        fig2 = go.Figure(go.Funnel(
            y=funnel["event_type"],
            x=funnel["sessions"],
            textinfo="value+percent initial",
            marker=dict(color=[COLORS["primary"], COLORS["secondary"],
                               COLORS["accent"], COLORS["warning"],
                               COLORS["success"]]),
        ))
        fig2.update_layout(
            title="Website Conversion Funnel",
            template="plotly_dark", height=400,
        )
        st.plotly_chart(fig2, use_container_width=True)

    with col2:
        # Order Status Distribution
        status_dist = query("""
            SELECT status, COUNT(*) AS cnt
            FROM orders GROUP BY status ORDER BY cnt DESC
        """)
        fig3 = px.pie(
            status_dist, values="cnt", names="status",
            title="Order Status Distribution",
            color_discrete_sequence=px.colors.qualitative.Set2,
            hole=0.4,
        )
        fig3.update_layout(template="plotly_dark", height=400)
        st.plotly_chart(fig3, use_container_width=True)


# ════════════════════════════════════════════════════════════════
#   PAGE 2  ·  REVENUE DEEP DIVE
# ════════════════════════════════════════════════════════════════
def page_revenue(filt: str):
    st.title("💰 Revenue Deep Dive")

    # ── MoM / YoY Growth ──
    growth = query(f"""
        WITH monthly AS (
            SELECT
                STRFTIME('%Y-%m', order_date) AS month,
                ROUND(SUM(total_amount), 2)   AS revenue
            FROM orders WHERE {filt}
            GROUP BY 1
        )
        SELECT
            month, revenue,
            LAG(revenue, 1)  OVER (ORDER BY month) AS prev_month,
            ROUND((revenue - LAG(revenue,1) OVER (ORDER BY month))
                / NULLIF(LAG(revenue,1) OVER (ORDER BY month),0)*100, 1)
                AS mom_pct,
            LAG(revenue, 12) OVER (ORDER BY month) AS prev_year,
            ROUND((revenue - LAG(revenue,12) OVER (ORDER BY month))
                / NULLIF(LAG(revenue,12) OVER (ORDER BY month),0)*100, 1)
                AS yoy_pct
        FROM monthly ORDER BY month
    """)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=growth["month"], y=growth["revenue"],
        name="Revenue", marker_color=COLORS["primary"], opacity=0.7,
    ))
    fig.add_trace(go.Scatter(
        x=growth["month"], y=growth["mom_pct"],
        name="MoM Growth %", yaxis="y2",
        line=dict(color=COLORS["accent"], width=2),
    ))
    fig.update_layout(
        title="Monthly Revenue & MoM Growth",
        yaxis=dict(title="Revenue ($)"),
        yaxis2=dict(title="MoM Growth %", overlaying="y", side="right"),
        template="plotly_dark", height=450, barmode="overlay",
    )
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        # Revenue by Channel
        channel = query(f"""
            SELECT c.acquisition_channel AS channel,
                   ROUND(SUM(o.total_amount), 2) AS revenue
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE {filt.replace('order_date', 'o.order_date').replace('status', 'o.status')}
            GROUP BY 1 ORDER BY revenue DESC
        """)
        fig_ch = px.bar(
            channel, x="revenue", y="channel", orientation="h",
            title="Revenue by Acquisition Channel",
            color="revenue", color_continuous_scale="Blues",
        )
        fig_ch.update_layout(template="plotly_dark", height=350, showlegend=False)
        st.plotly_chart(fig_ch, use_container_width=True)

    with col2:
        # Revenue by State (Top 10)
        geo = query(f"""
            SELECT c.state,
                   ROUND(SUM(o.total_amount), 2) AS revenue
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE {filt.replace('order_date', 'o.order_date').replace('status', 'o.status')}
            GROUP BY 1 ORDER BY revenue DESC LIMIT 10
        """)
        fig_geo = px.bar(
            geo, x="state", y="revenue",
            title="Top 10 States by Revenue",
            color="revenue", color_continuous_scale="Viridis",
        )
        fig_geo.update_layout(template="plotly_dark", height=350, showlegend=False)
        st.plotly_chart(fig_geo, use_container_width=True)

    # Discount Effectiveness
    st.subheader("Discount Effectiveness")
    disc = query(f"""
        SELECT
            CASE
                WHEN discount_amount = 0 THEN 'No Discount'
                WHEN discount_amount / NULLIF(total_amount + discount_amount, 0) < 0.10 THEN '1-9%'
                WHEN discount_amount / NULLIF(total_amount + discount_amount, 0) < 0.20 THEN '10-19%'
                ELSE '20%+'
            END AS tier,
            COUNT(*) AS orders,
            ROUND(AVG(total_amount), 2) AS avg_aov,
            ROUND(SUM(total_amount), 2) AS revenue
        FROM orders WHERE {filt}
        GROUP BY 1
    """)
    fig_disc = px.bar(
        disc, x="tier", y="revenue", text="orders",
        title="Revenue by Discount Tier",
        color="avg_aov", color_continuous_scale="RdYlGn",
    )
    fig_disc.update_layout(template="plotly_dark", height=350)
    st.plotly_chart(fig_disc, use_container_width=True)


# ════════════════════════════════════════════════════════════════
#   PAGE 3  ·  CUSTOMER ANALYTICS
# ════════════════════════════════════════════════════════════════
def page_customers(filt: str):
    st.title("👥 Customer Analytics")

    # ── RFM Segment Distribution ──
    rfm = query("""
        WITH rfm_raw AS (
            SELECT customer_id,
                CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(order_date)) AS INT) AS recency,
                COUNT(DISTINCT order_id) AS frequency,
                ROUND(SUM(total_amount), 2) AS monetary
            FROM orders WHERE status = 'completed'
            GROUP BY customer_id
        ),
        rfm_scored AS (
            SELECT *, NTILE(5) OVER (ORDER BY recency DESC) AS r,
                      NTILE(5) OVER (ORDER BY frequency)    AS f,
                      NTILE(5) OVER (ORDER BY monetary)     AS m
            FROM rfm_raw
        )
        SELECT
            CASE
                WHEN r>=4 AND f>=4 AND m>=4 THEN 'Champions'
                WHEN r>=3 AND f>=3 AND m>=3 THEN 'Loyal'
                WHEN r>=4 AND f<=2           THEN 'New'
                WHEN r>=3 AND f>=1 AND m>=2  THEN 'Potential Loyalist'
                WHEN r<=2 AND f>=3           THEN 'At Risk'
                WHEN r<=2 AND f<=2 AND m<=2  THEN 'Lost'
                WHEN r<=2 AND f>=2 AND m>=3  THEN 'Cant Lose'
                ELSE 'Need Attention'
            END AS segment,
            COUNT(*) AS customers,
            ROUND(AVG(monetary), 2) AS avg_value,
            ROUND(SUM(monetary), 2) AS total_value
        FROM rfm_scored
        GROUP BY segment ORDER BY total_value DESC
    """)

    col1, col2 = st.columns(2)

    with col1:
        fig_rfm = px.bar(
            rfm, x="segment", y="customers",
            title="Customer Segments (RFM)",
            color="avg_value", color_continuous_scale="Plasma",
            text="customers",
        )
        fig_rfm.update_layout(template="plotly_dark", height=400)
        st.plotly_chart(fig_rfm, use_container_width=True)

    with col2:
        fig_rfm2 = px.treemap(
            rfm, path=["segment"], values="total_value",
            title="Revenue by Customer Segment",
            color="avg_value", color_continuous_scale="Viridis",
        )
        fig_rfm2.update_layout(template="plotly_dark", height=400)
        st.plotly_chart(fig_rfm2, use_container_width=True)

    # ── Cohort Retention Heatmap ──
    st.subheader("Monthly Cohort Retention")
    cohort = query("""
        WITH fp AS (
            SELECT customer_id, STRFTIME('%Y-%m', MIN(order_date)) AS cohort
            FROM orders WHERE status='completed' GROUP BY customer_id
        ),
        activity AS (
            SELECT o.customer_id, fp.cohort,
                (CAST(STRFTIME('%Y', o.order_date) AS INT) - CAST(SUBSTR(fp.cohort,1,4) AS INT))*12
                + CAST(STRFTIME('%m', o.order_date) AS INT) - CAST(SUBSTR(fp.cohort,6,2) AS INT)
                AS months_since
            FROM orders o JOIN fp ON fp.customer_id = o.customer_id
            WHERE o.status='completed'
        ),
        sizes AS (
            SELECT cohort, COUNT(DISTINCT customer_id) AS sz FROM fp GROUP BY cohort
        )
        SELECT a.cohort, a.months_since,
            ROUND(COUNT(DISTINCT a.customer_id)*100.0 / s.sz, 1) AS retention
        FROM activity a JOIN sizes s ON s.cohort = a.cohort
        WHERE a.months_since BETWEEN 0 AND 11
        GROUP BY a.cohort, a.months_since
    """)

    if not cohort.empty:
        pivot = cohort.pivot(index="cohort", columns="months_since", values="retention")
        # Show only cohorts with enough data (at least 6 months)
        pivot = pivot.dropna(thresh=3)
        if not pivot.empty:
            fig_heat = px.imshow(
                pivot.values,
                labels=dict(x="Months Since First Purchase", y="Cohort", color="Retention %"),
                x=[str(c) for c in pivot.columns],
                y=list(pivot.index),
                color_continuous_scale="YlGnBu",
                title="Cohort Retention Heatmap (%)",
            )
            fig_heat.update_layout(template="plotly_dark", height=500)
            st.plotly_chart(fig_heat, use_container_width=True)

    # ── CLV by Channel ──
    st.subheader("Customer Lifetime Value by Channel")
    clv = query("""
        SELECT c.acquisition_channel AS channel,
            COUNT(DISTINCT c.customer_id) AS customers,
            ROUND(AVG(sub.ltv), 2) AS avg_clv,
            ROUND(MAX(sub.ltv), 2) AS max_clv
        FROM customers c
        JOIN (
            SELECT customer_id, SUM(total_amount) AS ltv
            FROM orders WHERE status='completed'
            GROUP BY customer_id
        ) sub ON sub.customer_id = c.customer_id
        GROUP BY c.acquisition_channel
        ORDER BY avg_clv DESC
    """)

    fig_clv = px.bar(
        clv, x="channel", y="avg_clv", text="customers",
        title="Average CLV by Acquisition Channel",
        color="avg_clv", color_continuous_scale="Tealgrn",
    )
    fig_clv.update_layout(template="plotly_dark", height=350)
    st.plotly_chart(fig_clv, use_container_width=True)

    # ── Churn Status ──
    st.subheader("Customer Activity Status")
    churn = query("""
        SELECT
            CASE
                WHEN days_since IS NULL   THEN 'Never Purchased'
                WHEN days_since <= 30     THEN 'Active (0-30d)'
                WHEN days_since <= 90     THEN 'Warm (31-90d)'
                WHEN days_since <= 180    THEN 'Cooling (91-180d)'
                ELSE 'Churned (180d+)'
            END AS status,
            COUNT(*) AS customers,
            ROUND(AVG(COALESCE(rev, 0)), 2) AS avg_revenue
        FROM (
            SELECT c.customer_id,
                CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(o.order_date)) AS INT) AS days_since,
                SUM(o.total_amount) AS rev
            FROM customers c
            LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status='completed'
            GROUP BY c.customer_id
        )
        GROUP BY 1
    """)
    fig_ch = px.pie(
        churn, values="customers", names="status",
        title="Customer Activity Status",
        color_discrete_sequence=px.colors.qualitative.Bold,
        hole=0.4,
    )
    fig_ch.update_layout(template="plotly_dark", height=400)
    st.plotly_chart(fig_ch, use_container_width=True)


# ════════════════════════════════════════════════════════════════
#   PAGE 4  ·  PRODUCT PERFORMANCE
# ════════════════════════════════════════════════════════════════
def page_products(filt: str):
    st.title("📦 Product Performance")

    # ── Category Revenue ──
    cat_rev = query(f"""
        SELECT p.category,
            SUM(oi.quantity) AS units,
            ROUND(SUM(oi.line_total), 2) AS revenue,
            ROUND(SUM(oi.line_total - p.unit_cost * oi.quantity), 2) AS profit,
            ROUND((SUM(oi.line_total) - SUM(p.unit_cost * oi.quantity))
                / NULLIF(SUM(oi.line_total),0)*100, 1) AS margin
        FROM order_items oi
        JOIN products p ON p.product_id = oi.product_id
        JOIN orders o   ON o.order_id = oi.order_id
        WHERE {filt.replace('order_date','o.order_date').replace('status','o.status')}
        GROUP BY p.category ORDER BY revenue DESC
    """)

    col1, col2 = st.columns(2)
    with col1:
        fig_cat = px.bar(
            cat_rev, x="category", y="revenue", text="units",
            title="Revenue by Category",
            color="category", color_discrete_map=CATEGORY_COLORS,
        )
        fig_cat.update_layout(template="plotly_dark", height=400, showlegend=False)
        st.plotly_chart(fig_cat, use_container_width=True)

    with col2:
        fig_margin = px.scatter(
            cat_rev, x="revenue", y="margin", size="units",
            color="category", color_discrete_map=CATEGORY_COLORS,
            title="Revenue vs Margin by Category",
            text="category",
        )
        fig_margin.update_layout(template="plotly_dark", height=400)
        st.plotly_chart(fig_margin, use_container_width=True)

    # ── Top 15 Products ──
    st.subheader("Top 15 Products by Revenue")
    top_prods = query(f"""
        SELECT p.product_name, p.category,
            SUM(oi.quantity) AS units,
            ROUND(SUM(oi.line_total), 2) AS revenue,
            ROUND((SUM(oi.line_total) - SUM(p.unit_cost * oi.quantity))
                / NULLIF(SUM(oi.line_total),0)*100, 1) AS margin
        FROM order_items oi
        JOIN products p ON p.product_id = oi.product_id
        JOIN orders o   ON o.order_id = oi.order_id
        WHERE {filt.replace('order_date','o.order_date').replace('status','o.status')}
        GROUP BY p.product_id, p.product_name, p.category
        ORDER BY revenue DESC LIMIT 15
    """)

    fig_top = px.bar(
        top_prods, x="revenue", y="product_name", orientation="h",
        color="category", color_discrete_map=CATEGORY_COLORS,
        title="Top 15 Products",
    )
    fig_top.update_layout(
        template="plotly_dark", height=500,
        yaxis=dict(categoryorder="total ascending"),
    )
    st.plotly_chart(fig_top, use_container_width=True)

    # ── Category Trend Over Time ──
    st.subheader("Category Revenue Over Time")
    cat_trend = query(f"""
        SELECT STRFTIME('%Y-%m', o.order_date) AS month,
            p.category,
            ROUND(SUM(oi.line_total), 2) AS revenue
        FROM order_items oi
        JOIN products p ON p.product_id = oi.product_id
        JOIN orders o   ON o.order_id = oi.order_id
        WHERE {filt.replace('order_date','o.order_date').replace('status','o.status')}
        GROUP BY 1, p.category ORDER BY 1
    """)

    fig_trend = px.line(
        cat_trend, x="month", y="revenue", color="category",
        color_discrete_map=CATEGORY_COLORS,
        title="Monthly Revenue by Category",
    )
    fig_trend.update_layout(template="plotly_dark", height=400)
    st.plotly_chart(fig_trend, use_container_width=True)


# ════════════════════════════════════════════════════════════════
#   MAIN
# ════════════════════════════════════════════════════════════════
def main():
    page, years, statuses = render_sidebar()

    if not years or not statuses:
        st.warning("Please select at least one year and one status.")
        return

    filt = year_filter_clause(years, statuses)

    if page == "Executive Overview":
        page_executive(filt)
    elif page == "Revenue Deep Dive":
        page_revenue(filt)
    elif page == "Customer Analytics":
        page_customers(filt)
    elif page == "Product Performance":
        page_products(filt)


if __name__ == "__main__":
    main()
