"""
Test Suite for E-Commerce Analytics SQL Queries
================================================
Validates data integrity, query correctness, and business logic.
Run with: pytest tests/test_queries.py -v
"""

import sqlite3
from pathlib import Path

import pandas as pd
import pytest

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ecommerce.db"


@pytest.fixture(scope="module")
def conn():
    """Shared database connection for all tests."""
    if not DB_PATH.exists():
        pytest.skip("Database not found. Run `python data/generate_data.py` first.")
    connection = sqlite3.connect(DB_PATH)
    yield connection
    connection.close()


# ── Data Integrity Tests ─────────────────────────────────────


class TestDataIntegrity:
    """Verify the generated data meets expected constraints."""

    def test_customers_count(self, conn):
        df = pd.read_sql_query("SELECT COUNT(*) AS cnt FROM customers", conn)
        assert df["cnt"].iloc[0] == 5000

    def test_products_count(self, conn):
        df = pd.read_sql_query("SELECT COUNT(*) AS cnt FROM products", conn)
        assert df["cnt"].iloc[0] == 75

    def test_orders_exist(self, conn):
        df = pd.read_sql_query("SELECT COUNT(*) AS cnt FROM orders", conn)
        assert df["cnt"].iloc[0] > 10000, "Expected at least 10k orders"

    def test_order_items_exist(self, conn):
        df = pd.read_sql_query("SELECT COUNT(*) AS cnt FROM order_items", conn)
        assert df["cnt"].iloc[0] > 15000, "Expected at least 15k order items"

    def test_no_orphan_orders(self, conn):
        """Every order should reference a valid customer."""
        df = pd.read_sql_query("""
            SELECT COUNT(*) AS cnt
            FROM orders o
            LEFT JOIN customers c ON c.customer_id = o.customer_id
            WHERE c.customer_id IS NULL
        """, conn)
        assert df["cnt"].iloc[0] == 0, "Found orders with invalid customer_id"

    def test_no_orphan_items(self, conn):
        """Every order item should reference a valid order and product."""
        df = pd.read_sql_query("""
            SELECT COUNT(*) AS cnt
            FROM order_items oi
            LEFT JOIN orders o   ON o.order_id   = oi.order_id
            LEFT JOIN products p ON p.product_id  = oi.product_id
            WHERE o.order_id IS NULL OR p.product_id IS NULL
        """, conn)
        assert df["cnt"].iloc[0] == 0

    def test_positive_amounts(self, conn):
        df = pd.read_sql_query("""
            SELECT COUNT(*) AS cnt FROM orders
            WHERE total_amount < 0
        """, conn)
        assert df["cnt"].iloc[0] == 0, "Found negative order amounts"

    def test_valid_statuses(self, conn):
        valid = {"completed", "shipped", "processing", "cancelled", "refunded"}
        df = pd.read_sql_query("SELECT DISTINCT status FROM orders", conn)
        actual = set(df["status"].tolist())
        assert actual.issubset(valid), f"Unexpected statuses: {actual - valid}"

    def test_date_range(self, conn):
        df = pd.read_sql_query("""
            SELECT MIN(order_date) AS mn, MAX(order_date) AS mx FROM orders
        """, conn)
        assert df["mn"].iloc[0] >= "2023-01-01"
        assert df["mx"].iloc[0] <= "2025-12-31"

    def test_product_cost_less_than_price(self, conn):
        df = pd.read_sql_query("""
            SELECT COUNT(*) AS cnt FROM products
            WHERE unit_cost >= unit_price
        """, conn)
        assert df["cnt"].iloc[0] == 0, "Found products where cost >= price"


# ── Revenue Query Tests ──────────────────────────────────────


class TestRevenueQueries:
    """Verify revenue analysis queries produce valid results."""

    def test_monthly_revenue_no_nulls(self, conn):
        df = pd.read_sql_query("""
            SELECT STRFTIME('%Y-%m', order_date) AS month,
                   ROUND(SUM(total_amount), 2) AS revenue
            FROM orders WHERE status = 'completed'
            GROUP BY 1 ORDER BY 1
        """, conn)
        assert not df.empty
        assert df["revenue"].notna().all()
        assert (df["revenue"] > 0).all()

    def test_running_total_monotonic(self, conn):
        df = pd.read_sql_query("""
            SELECT STRFTIME('%Y-%m', order_date) AS month,
                SUM(SUM(total_amount)) OVER (
                    ORDER BY STRFTIME('%Y-%m', order_date)
                ) AS cumulative
            FROM orders WHERE status = 'completed'
            GROUP BY 1 ORDER BY 1
        """, conn)
        # Cumulative revenue should be monotonically increasing
        assert (df["cumulative"].diff().dropna() >= 0).all()

    def test_channel_revenue_sums_to_total(self, conn):
        channel_total = pd.read_sql_query("""
            SELECT ROUND(SUM(o.total_amount), 2) AS rev
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE o.status = 'completed'
        """, conn)["rev"].iloc[0]

        overall_total = pd.read_sql_query("""
            SELECT ROUND(SUM(total_amount), 2) AS rev
            FROM orders WHERE status = 'completed'
        """, conn)["rev"].iloc[0]

        assert abs(channel_total - overall_total) < 0.02


# ── Customer Segmentation Tests ──────────────────────────────


class TestCustomerSegmentation:
    """Verify RFM and cohort queries."""

    def test_rfm_covers_all_completed_customers(self, conn):
        rfm_count = pd.read_sql_query("""
            SELECT COUNT(DISTINCT customer_id) AS cnt
            FROM orders WHERE status = 'completed'
        """, conn)["cnt"].iloc[0]

        rfm_result = pd.read_sql_query("""
            WITH rfm AS (
                SELECT customer_id,
                    NTILE(5) OVER (ORDER BY MAX(order_date) DESC) AS r,
                    NTILE(5) OVER (ORDER BY COUNT(*)) AS f,
                    NTILE(5) OVER (ORDER BY SUM(total_amount)) AS m
                FROM orders WHERE status='completed'
                GROUP BY customer_id
            )
            SELECT COUNT(*) AS cnt FROM rfm
        """, conn)["cnt"].iloc[0]

        assert rfm_count == rfm_result

    def test_cohort_retention_month0_is_100(self, conn):
        """Month-0 retention should always be 100% for every cohort."""
        df = pd.read_sql_query("""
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
            sizes AS (SELECT cohort, COUNT(DISTINCT customer_id) AS sz FROM fp GROUP BY cohort)
            SELECT a.cohort,
                ROUND(COUNT(DISTINCT a.customer_id)*100.0 / s.sz, 1) AS retention
            FROM activity a JOIN sizes s ON s.cohort = a.cohort
            WHERE a.months_since = 0
            GROUP BY a.cohort
        """, conn)
        assert (df["retention"] == 100.0).all(), "Month-0 retention should be 100%"


# ── Product Analytics Tests ──────────────────────────────────


class TestProductAnalytics:
    """Verify product query correctness."""

    def test_category_count(self, conn):
        df = pd.read_sql_query(
            "SELECT DISTINCT category FROM products", conn
        )
        assert len(df) == 5

    def test_top_products_limited(self, conn):
        df = pd.read_sql_query("""
            SELECT p.product_id, SUM(oi.line_total) AS rev
            FROM order_items oi
            JOIN products p ON p.product_id = oi.product_id
            JOIN orders o   ON o.order_id = oi.order_id
            WHERE o.status = 'completed'
            GROUP BY p.product_id
            ORDER BY rev DESC LIMIT 15
        """, conn)
        assert len(df) == 15
        assert (df["rev"] > 0).all()

    def test_pareto_cumulative_reaches_100(self, conn):
        df = pd.read_sql_query("""
            WITH pr AS (
                SELECT p.product_id, SUM(oi.line_total) AS rev
                FROM order_items oi
                JOIN products p ON p.product_id = oi.product_id
                JOIN orders o   ON o.order_id = oi.order_id
                WHERE o.status='completed'
                GROUP BY p.product_id
            ),
            ranked AS (
                SELECT *, SUM(rev) OVER () AS total,
                    SUM(rev) OVER (ORDER BY rev DESC ROWS UNBOUNDED PRECEDING) AS cum
                FROM pr
            )
            SELECT ROUND(MAX(cum/total)*100, 1) AS max_cum FROM ranked
        """, conn)
        assert df["max_cum"].iloc[0] == 100.0


# ── Funnel Tests ─────────────────────────────────────────────


class TestFunnel:
    """Verify conversion funnel logic."""

    def test_funnel_decreasing(self, conn):
        df = pd.read_sql_query("""
            SELECT event_type,
                COUNT(DISTINCT session_id) AS sessions,
                CASE event_type
                    WHEN 'page_view' THEN 1
                    WHEN 'product_view' THEN 2
                    WHEN 'add_to_cart' THEN 3
                    WHEN 'begin_checkout' THEN 4
                    WHEN 'purchase' THEN 5
                END AS step
            FROM web_events GROUP BY event_type ORDER BY step
        """, conn)
        sessions = df["sessions"].tolist()
        # Each step should have fewer or equal sessions than the previous
        for i in range(1, len(sessions)):
            assert sessions[i] <= sessions[i - 1], (
                f"Funnel step {i} ({sessions[i]}) > step {i-1} ({sessions[i-1]})"
            )
