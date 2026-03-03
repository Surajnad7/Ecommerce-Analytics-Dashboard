-- ============================================================
-- 03  ·  CUSTOMER SEGMENTATION & COHORT ANALYSIS
-- ============================================================
-- Demonstrates: Multi-level CTEs, RFM Segmentation, Cohort
--   Retention, LTV, NTILE, Window Functions, CASE Logic
-- ============================================================


-- ─── 3.1  RFM Segmentation ──────────────────────────────────
-- Recency · Frequency · Monetary scoring (1–5 quintiles)
WITH rfm_raw AS (
    SELECT
        customer_id,
        CAST(JULIANDAY('2025-12-31') - JULIANDAY(MAX(order_date)) AS INT)
                                                             AS recency_days,
        COUNT(DISTINCT order_id)                             AS frequency,
        ROUND(SUM(total_amount), 2)                          AS monetary
    FROM orders
    WHERE status = 'completed'
    GROUP BY customer_id
),
rfm_scored AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        NTILE(5) OVER (ORDER BY recency_days DESC)          AS r_score,
        NTILE(5) OVER (ORDER BY frequency     ASC)          AS f_score,
        NTILE(5) OVER (ORDER BY monetary      ASC)          AS m_score
    FROM rfm_raw
),
rfm_segments AS (
    SELECT
        *,
        r_score * 100 + f_score * 10 + m_score              AS rfm_combined,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4
                THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3
                THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2
                THEN 'New Customers'
            WHEN r_score >= 3 AND f_score >= 1 AND m_score >= 2
                THEN 'Potential Loyalists'
            WHEN r_score <= 2 AND f_score >= 3
                THEN 'At Risk'
            WHEN r_score <= 2 AND f_score <= 2 AND m_score <= 2
                THEN 'Lost'
            WHEN r_score <= 2 AND f_score >= 2 AND m_score >= 3
                THEN 'Cant Lose Them'
            ELSE 'Need Attention'
        END AS segment
    FROM rfm_scored
)
SELECT
    segment,
    COUNT(*)                                                 AS customers,
    ROUND(AVG(recency_days), 0)                              AS avg_recency,
    ROUND(AVG(frequency), 1)                                 AS avg_frequency,
    ROUND(AVG(monetary), 2)                                  AS avg_monetary,
    ROUND(SUM(monetary), 2)                                  AS total_revenue
FROM rfm_segments
GROUP BY segment
ORDER BY total_revenue DESC;


-- ─── 3.2  Monthly Cohort Retention ──────────────────────────
-- Tracks % of customers who return N months after first purchase
WITH first_purchase AS (
    SELECT
        customer_id,
        STRFTIME('%Y-%m', MIN(order_date))                   AS cohort_month
    FROM orders
    WHERE status = 'completed'
    GROUP BY customer_id
),
activity AS (
    SELECT
        o.customer_id,
        fp.cohort_month,
        STRFTIME('%Y-%m', o.order_date)                      AS order_month,
        -- Months since first purchase
        (CAST(STRFTIME('%Y', o.order_date) AS INT) -
         CAST(SUBSTR(fp.cohort_month, 1, 4) AS INT)) * 12
        + (CAST(STRFTIME('%m', o.order_date) AS INT) -
           CAST(SUBSTR(fp.cohort_month, 6, 2) AS INT))      AS months_since
    FROM orders o
    JOIN first_purchase fp ON fp.customer_id = o.customer_id
    WHERE o.status = 'completed'
),
cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_id)                          AS cohort_size
    FROM first_purchase
    GROUP BY cohort_month
),
retention AS (
    SELECT
        a.cohort_month,
        a.months_since,
        COUNT(DISTINCT a.customer_id)                        AS active_customers
    FROM activity a
    GROUP BY a.cohort_month, a.months_since
)
SELECT
    r.cohort_month,
    cs.cohort_size,
    r.months_since,
    r.active_customers,
    ROUND(r.active_customers * 100.0 / cs.cohort_size, 1)   AS retention_pct
FROM retention r
JOIN cohort_sizes cs ON cs.cohort_month = r.cohort_month
WHERE r.months_since BETWEEN 0 AND 12
ORDER BY r.cohort_month, r.months_since;


-- ─── 3.3  Customer Lifetime Value (CLV) ─────────────────────
WITH customer_stats AS (
    SELECT
        c.customer_id,
        c.acquisition_channel,
        c.signup_date,
        COUNT(DISTINCT o.order_id)                           AS total_orders,
        ROUND(SUM(o.total_amount), 2)                        AS lifetime_revenue,
        ROUND(AVG(o.total_amount), 2)                        AS avg_order_value,
        MIN(o.order_date)                                    AS first_order,
        MAX(o.order_date)                                    AS last_order,
        -- Customer lifespan in months
        ROUND(
            (JULIANDAY(MAX(o.order_date)) -
             JULIANDAY(MIN(o.order_date))) / 30.44, 1
        )                                                    AS lifespan_months
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    WHERE o.status = 'completed'
    GROUP BY c.customer_id, c.acquisition_channel, c.signup_date
)
SELECT
    acquisition_channel,
    COUNT(*)                                                 AS customers,
    ROUND(AVG(total_orders), 1)                              AS avg_orders,
    ROUND(AVG(avg_order_value), 2)                           AS avg_aov,
    ROUND(AVG(lifetime_revenue), 2)                          AS avg_clv,
    ROUND(AVG(lifespan_months), 1)                           AS avg_lifespan_mo,
    ROUND(SUM(lifetime_revenue), 2)                          AS total_revenue,
    -- Revenue per month of customer lifespan
    ROUND(AVG(
        CASE WHEN lifespan_months > 0
             THEN lifetime_revenue / lifespan_months
             ELSE lifetime_revenue
        END
    ), 2)                                                    AS avg_monthly_value
FROM customer_stats
GROUP BY acquisition_channel
ORDER BY avg_clv DESC;


-- ─── 3.4  New vs Returning Customer Revenue Split ───────────
WITH first_orders AS (
    SELECT
        customer_id,
        MIN(order_date) AS first_order_date
    FROM orders
    WHERE status = 'completed'
    GROUP BY customer_id
),
classified AS (
    SELECT
        STRFTIME('%Y-%m', o.order_date)                      AS month,
        CASE
            WHEN o.order_date = fo.first_order_date THEN 'New'
            ELSE 'Returning'
        END                                                  AS customer_type,
        o.total_amount
    FROM orders o
    JOIN first_orders fo ON fo.customer_id = o.customer_id
    WHERE o.status = 'completed'
)
SELECT
    month,
    customer_type,
    COUNT(*)                                                 AS orders,
    ROUND(SUM(total_amount), 2)                              AS revenue,
    ROUND(AVG(total_amount), 2)                              AS avg_order_value
FROM classified
GROUP BY month, customer_type
ORDER BY month, customer_type;


-- ─── 3.5  Customer Churn Identification ─────────────────────
-- Customers with no order in the last 90 days (as of 2025-12-31)
WITH last_activity AS (
    SELECT
        c.customer_id,
        c.first_name || ' ' || c.last_name                  AS customer_name,
        c.acquisition_channel,
        MAX(o.order_date)                                    AS last_order_date,
        COUNT(DISTINCT o.order_id)                           AS lifetime_orders,
        ROUND(SUM(o.total_amount), 2)                        AS lifetime_revenue,
        CAST(
            JULIANDAY('2025-12-31') - JULIANDAY(MAX(o.order_date))
        AS INT)                                              AS days_since_last_order
    FROM customers c
    LEFT JOIN orders o ON o.customer_id = c.customer_id
                       AND o.status = 'completed'
    GROUP BY c.customer_id, customer_name, c.acquisition_channel
)
SELECT
    CASE
        WHEN days_since_last_order IS NULL   THEN 'Never Purchased'
        WHEN days_since_last_order <= 30     THEN 'Active (0-30d)'
        WHEN days_since_last_order <= 90     THEN 'Warm (31-90d)'
        WHEN days_since_last_order <= 180    THEN 'Cooling (91-180d)'
        ELSE                                      'Churned (180d+)'
    END                                                      AS activity_status,
    COUNT(*)                                                 AS customers,
    ROUND(AVG(lifetime_orders), 1)                           AS avg_orders,
    ROUND(AVG(lifetime_revenue), 2)                          AS avg_revenue,
    ROUND(SUM(lifetime_revenue), 2)                          AS total_at_risk_rev
FROM last_activity
GROUP BY 1
ORDER BY
    CASE activity_status
        WHEN 'Active (0-30d)'    THEN 1
        WHEN 'Warm (31-90d)'     THEN 2
        WHEN 'Cooling (91-180d)' THEN 3
        WHEN 'Churned (180d+)'   THEN 4
        ELSE 5
    END;
