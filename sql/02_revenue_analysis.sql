-- ============================================================
-- 02  ·  REVENUE ANALYSIS
-- ============================================================
-- Demonstrates: CTEs, Window Functions (LAG, SUM OVER,
--   AVG OVER), Date Manipulation, Period-over-Period Growth
-- ============================================================


-- ─── 2.1  Monthly Revenue with MoM & YoY Growth ─────────────
WITH monthly AS (
    SELECT
        STRFTIME('%Y-%m', order_date)                       AS month,
        STRFTIME('%Y',    order_date)                       AS yr,
        STRFTIME('%m',    order_date)                       AS mo,
        COUNT(DISTINCT order_id)                            AS total_orders,
        COUNT(DISTINCT customer_id)                         AS unique_customers,
        ROUND(SUM(total_amount), 2)                         AS revenue,
        ROUND(SUM(discount_amount), 2)                      AS total_discounts,
        ROUND(AVG(total_amount), 2)                         AS avg_order_value
    FROM orders
    WHERE status = 'completed'
    GROUP BY 1, 2, 3
),
with_growth AS (
    SELECT
        month,
        total_orders,
        unique_customers,
        revenue,
        total_discounts,
        avg_order_value,
        -- Month-over-Month growth
        LAG(revenue, 1)  OVER (ORDER BY month)              AS prev_month_rev,
        ROUND(
            (revenue - LAG(revenue, 1) OVER (ORDER BY month))
            / NULLIF(LAG(revenue, 1) OVER (ORDER BY month), 0) * 100,
            1
        )                                                    AS mom_growth_pct,
        -- Year-over-Year growth
        LAG(revenue, 12) OVER (ORDER BY month)               AS prev_year_rev,
        ROUND(
            (revenue - LAG(revenue, 12) OVER (ORDER BY month))
            / NULLIF(LAG(revenue, 12) OVER (ORDER BY month), 0) * 100,
            1
        )                                                    AS yoy_growth_pct
    FROM monthly
)
SELECT * FROM with_growth ORDER BY month;


-- ─── 2.2  Cumulative Revenue (Running Total) ────────────────
SELECT
    STRFTIME('%Y-%m', order_date)                            AS month,
    ROUND(SUM(total_amount), 2)                              AS monthly_revenue,
    ROUND(
        SUM(SUM(total_amount)) OVER (ORDER BY STRFTIME('%Y-%m', order_date)),
        2
    )                                                        AS cumulative_revenue
FROM orders
WHERE status = 'completed'
GROUP BY 1
ORDER BY 1;


-- ─── 2.3  3-Month Rolling Average Revenue ───────────────────
WITH monthly_rev AS (
    SELECT
        STRFTIME('%Y-%m', order_date) AS month,
        ROUND(SUM(total_amount), 2)   AS revenue
    FROM orders
    WHERE status = 'completed'
    GROUP BY 1
)
SELECT
    month,
    revenue,
    ROUND(
        AVG(revenue) OVER (
            ORDER BY month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS rolling_3mo_avg
FROM monthly_rev
ORDER BY month;


-- ─── 2.4  Revenue by Acquisition Channel ────────────────────
SELECT
    c.acquisition_channel,
    COUNT(DISTINCT o.order_id)                               AS orders,
    COUNT(DISTINCT o.customer_id)                            AS customers,
    ROUND(SUM(o.total_amount), 2)                            AS revenue,
    ROUND(AVG(o.total_amount), 2)                            AS avg_order_value,
    ROUND(SUM(o.total_amount) * 100.0 / (
        SELECT SUM(total_amount) FROM orders WHERE status = 'completed'
    ), 1)                                                    AS revenue_share_pct
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.status = 'completed'
GROUP BY c.acquisition_channel
ORDER BY revenue DESC;


-- ─── 2.5  Revenue by State (Top 10) ─────────────────────────
SELECT
    c.state,
    COUNT(DISTINCT o.customer_id)  AS customers,
    COUNT(DISTINCT o.order_id)     AS orders,
    ROUND(SUM(o.total_amount), 2)  AS revenue,
    RANK() OVER (ORDER BY SUM(o.total_amount) DESC) AS revenue_rank
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.status = 'completed'
GROUP BY c.state
ORDER BY revenue DESC
LIMIT 10;


-- ─── 2.6  Quarterly Revenue with Sequential Growth ──────────
WITH quarterly AS (
    SELECT
        STRFTIME('%Y', order_date) || '-Q' ||
            CASE
                WHEN CAST(STRFTIME('%m', order_date) AS INT) BETWEEN 1 AND 3  THEN '1'
                WHEN CAST(STRFTIME('%m', order_date) AS INT) BETWEEN 4 AND 6  THEN '2'
                WHEN CAST(STRFTIME('%m', order_date) AS INT) BETWEEN 7 AND 9  THEN '3'
                ELSE '4'
            END                                              AS quarter,
        ROUND(SUM(total_amount), 2)                          AS revenue,
        COUNT(DISTINCT order_id)                             AS orders
    FROM orders
    WHERE status = 'completed'
    GROUP BY 1
)
SELECT
    quarter,
    revenue,
    orders,
    LAG(revenue) OVER (ORDER BY quarter)                     AS prev_qtr_rev,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY quarter))
        / NULLIF(LAG(revenue) OVER (ORDER BY quarter), 0) * 100,
        1
    )                                                        AS qoq_growth_pct
FROM quarterly
ORDER BY quarter;
