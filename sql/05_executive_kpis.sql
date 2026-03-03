-- ============================================================
-- 05  ·  EXECUTIVE KPIs & CONVERSION FUNNEL
-- ============================================================
-- Demonstrates: UNION ALL for KPI cards, Funnel Analysis,
--   Correlated Subqueries, Complex Aggregations
-- ============================================================


-- ─── 5.1  Executive Dashboard KPI Summary ───────────────────
-- Returns key metrics in a single result set for dashboard cards
SELECT 'Total Revenue'          AS metric,
       ROUND(SUM(total_amount), 2) AS value,
       NULL                     AS comparison
FROM orders WHERE status = 'completed'

UNION ALL

SELECT 'Total Orders',
       COUNT(DISTINCT order_id),
       NULL
FROM orders WHERE status = 'completed'

UNION ALL

SELECT 'Unique Customers',
       COUNT(DISTINCT customer_id),
       NULL
FROM orders WHERE status = 'completed'

UNION ALL

SELECT 'Avg Order Value',
       ROUND(AVG(total_amount), 2),
       NULL
FROM orders WHERE status = 'completed'

UNION ALL

SELECT 'Cancellation Rate %',
       ROUND(
           SUM(CASE WHEN status IN ('cancelled', 'refunded') THEN 1 ELSE 0 END)
           * 100.0 / COUNT(*), 1
       ),
       NULL
FROM orders

UNION ALL

SELECT 'Avg Items Per Order',
       ROUND(AVG(item_count), 1),
       NULL
FROM (
    SELECT order_id, COUNT(*) AS item_count
    FROM order_items GROUP BY order_id
);


-- ─── 5.2  Website Conversion Funnel ─────────────────────────
WITH funnel AS (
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
    FROM web_events
    GROUP BY event_type
)
SELECT
    event_type                                               AS funnel_step,
    sessions,
    FIRST_VALUE(sessions) OVER (ORDER BY step_order)         AS top_of_funnel,
    ROUND(
        sessions * 100.0 /
        FIRST_VALUE(sessions) OVER (ORDER BY step_order),
        1
    )                                                        AS pct_of_top,
    LAG(sessions) OVER (ORDER BY step_order)                 AS prev_step_sessions,
    ROUND(
        sessions * 100.0 /
        NULLIF(LAG(sessions) OVER (ORDER BY step_order), 0),
        1
    )                                                        AS step_conversion_pct
FROM funnel
ORDER BY step_order;


-- ─── 5.3  Daily Revenue for Anomaly Detection ───────────────
WITH daily AS (
    SELECT
        order_date,
        COUNT(DISTINCT order_id)   AS orders,
        ROUND(SUM(total_amount), 2) AS revenue
    FROM orders
    WHERE status = 'completed'
    GROUP BY order_date
),
with_stats AS (
    SELECT
        order_date,
        orders,
        revenue,
        ROUND(AVG(revenue) OVER (
            ORDER BY order_date
            ROWS BETWEEN 14 PRECEDING AND 1 PRECEDING
        ), 2)                                                AS trailing_14d_avg,
        ROUND(
            -- Population std over trailing 14 days
            AVG(revenue * revenue) OVER (
                ORDER BY order_date
                ROWS BETWEEN 14 PRECEDING AND 1 PRECEDING
            ) -
            AVG(revenue) OVER (
                ORDER BY order_date
                ROWS BETWEEN 14 PRECEDING AND 1 PRECEDING
            ) * AVG(revenue) OVER (
                ORDER BY order_date
                ROWS BETWEEN 14 PRECEDING AND 1 PRECEDING
            ),
            2
        )                                                    AS variance_proxy
    FROM daily
)
SELECT
    order_date,
    orders,
    revenue,
    trailing_14d_avg,
    CASE
        WHEN trailing_14d_avg IS NOT NULL
         AND ABS(revenue - trailing_14d_avg) > trailing_14d_avg * 0.5
        THEN 'ANOMALY'
        ELSE 'NORMAL'
    END                                                      AS flag
FROM with_stats
ORDER BY order_date;


-- ─── 5.4  Discount Effectiveness Analysis ───────────────────
WITH discount_buckets AS (
    SELECT
        o.order_id,
        o.total_amount,
        o.discount_amount,
        CASE
            WHEN o.discount_amount = 0                     THEN 'No Discount'
            WHEN o.discount_amount / NULLIF(o.total_amount + o.discount_amount, 0) < 0.10
                                                           THEN '1-9%'
            WHEN o.discount_amount / NULLIF(o.total_amount + o.discount_amount, 0) < 0.20
                                                           THEN '10-19%'
            ELSE                                                '20%+'
        END AS discount_tier
    FROM orders o
    WHERE o.status = 'completed'
)
SELECT
    discount_tier,
    COUNT(*)                        AS orders,
    ROUND(AVG(total_amount), 2)     AS avg_order_value,
    ROUND(SUM(total_amount), 2)     AS total_revenue,
    ROUND(SUM(discount_amount), 2)  AS total_discounts_given,
    ROUND(
        SUM(total_amount) * 100.0 / (
            SELECT SUM(total_amount) FROM orders WHERE status = 'completed'
        ), 1
    )                               AS revenue_share_pct
FROM discount_buckets
GROUP BY discount_tier
ORDER BY
    CASE discount_tier
        WHEN 'No Discount' THEN 1
        WHEN '1-9%'        THEN 2
        WHEN '10-19%'      THEN 3
        ELSE 4
    END;


-- ─── 5.5  Year-over-Year Comparison Table ───────────────────
WITH yearly AS (
    SELECT
        STRFTIME('%Y', order_date)                           AS year,
        COUNT(DISTINCT order_id)                             AS orders,
        COUNT(DISTINCT customer_id)                          AS customers,
        ROUND(SUM(total_amount), 2)                          AS revenue,
        ROUND(AVG(total_amount), 2)                          AS aov,
        SUM(CASE WHEN status IN ('cancelled','refunded')
                 THEN 1 ELSE 0 END)                          AS cancelled_orders
    FROM orders
    GROUP BY 1
)
SELECT
    year,
    orders,
    customers,
    revenue,
    aov,
    cancelled_orders,
    LAG(revenue) OVER (ORDER BY year)                        AS prev_year_rev,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY year))
        / NULLIF(LAG(revenue) OVER (ORDER BY year), 0) * 100,
        1
    )                                                        AS yoy_growth_pct
FROM yearly
ORDER BY year;
