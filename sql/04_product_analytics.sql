-- ============================================================
-- 04  ·  PRODUCT ANALYTICS
-- ============================================================
-- Demonstrates: Subqueries, DENSE_RANK, Margin Analysis,
--   Product Affinity (Self-Join), Pareto Analysis
-- ============================================================


-- ─── 4.1  Top 15 Products by Revenue ────────────────────────
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.subcategory,
    SUM(oi.quantity)                                          AS units_sold,
    ROUND(SUM(oi.line_total), 2)                             AS revenue,
    ROUND(SUM(oi.line_total - (p.unit_cost * oi.quantity)), 2)
                                                             AS gross_profit,
    ROUND(
        (SUM(oi.line_total) - SUM(p.unit_cost * oi.quantity))
        / NULLIF(SUM(oi.line_total), 0) * 100, 1
    )                                                        AS margin_pct,
    DENSE_RANK() OVER (ORDER BY SUM(oi.line_total) DESC)     AS revenue_rank
FROM order_items oi
JOIN products p  ON p.product_id = oi.product_id
JOIN orders o    ON o.order_id   = oi.order_id
WHERE o.status = 'completed'
GROUP BY p.product_id, p.product_name, p.category, p.subcategory
ORDER BY revenue DESC
LIMIT 15;


-- ─── 4.2  Category Performance Summary ──────────────────────
SELECT
    p.category,
    COUNT(DISTINCT oi.order_id)                              AS orders,
    SUM(oi.quantity)                                         AS units_sold,
    ROUND(SUM(oi.line_total), 2)                             AS revenue,
    ROUND(SUM(oi.line_total) * 100.0 / (
        SELECT SUM(line_total) FROM order_items oi2
        JOIN orders o2 ON o2.order_id = oi2.order_id
        WHERE o2.status = 'completed'
    ), 1)                                                    AS revenue_share_pct,
    ROUND(SUM(oi.line_total - p.unit_cost * oi.quantity), 2) AS gross_profit,
    ROUND(
        (SUM(oi.line_total) - SUM(p.unit_cost * oi.quantity))
        / NULLIF(SUM(oi.line_total), 0) * 100, 1
    )                                                        AS margin_pct,
    ROUND(AVG(oi.discount_pct) * 100, 1)                     AS avg_discount_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
JOIN orders o   ON o.order_id   = oi.order_id
WHERE o.status = 'completed'
GROUP BY p.category
ORDER BY revenue DESC;


-- ─── 4.3  Monthly Category Trend (Pivot-style) ──────────────
SELECT
    STRFTIME('%Y-%m', o.order_date)                          AS month,
    ROUND(SUM(CASE WHEN p.category = 'Electronics'
                   THEN oi.line_total ELSE 0 END), 2)        AS electronics,
    ROUND(SUM(CASE WHEN p.category = 'Clothing'
                   THEN oi.line_total ELSE 0 END), 2)        AS clothing,
    ROUND(SUM(CASE WHEN p.category = 'Home & Kitchen'
                   THEN oi.line_total ELSE 0 END), 2)        AS home_kitchen,
    ROUND(SUM(CASE WHEN p.category = 'Books'
                   THEN oi.line_total ELSE 0 END), 2)        AS books,
    ROUND(SUM(CASE WHEN p.category = 'Sports & Outdoors'
                   THEN oi.line_total ELSE 0 END), 2)        AS sports_outdoors
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
JOIN orders o   ON o.order_id   = oi.order_id
WHERE o.status = 'completed'
GROUP BY 1
ORDER BY 1;


-- ─── 4.4  Product Affinity — Frequently Bought Together ─────
-- Self-join on order_items to find product pairs
WITH pairs AS (
    SELECT
        a.product_id AS product_a,
        b.product_id AS product_b,
        COUNT(DISTINCT a.order_id) AS times_bought_together
    FROM order_items a
    JOIN order_items b ON a.order_id = b.order_id
                       AND a.product_id < b.product_id
    JOIN orders o      ON o.order_id = a.order_id
    WHERE o.status = 'completed'
    GROUP BY a.product_id, b.product_id
    HAVING COUNT(DISTINCT a.order_id) >= 5
)
SELECT
    pa.product_name AS product_a_name,
    pa.category     AS category_a,
    pb.product_name AS product_b_name,
    pb.category     AS category_b,
    p.times_bought_together,
    DENSE_RANK() OVER (ORDER BY p.times_bought_together DESC) AS pair_rank
FROM pairs p
JOIN products pa ON pa.product_id = p.product_a
JOIN products pb ON pb.product_id = p.product_b
ORDER BY times_bought_together DESC
LIMIT 20;


-- ─── 4.5  Pareto Analysis (80/20 Rule) ──────────────────────
-- What % of products drive 80% of revenue?
WITH product_rev AS (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        ROUND(SUM(oi.line_total), 2)                         AS revenue
    FROM order_items oi
    JOIN products p ON p.product_id = oi.product_id
    JOIN orders o   ON o.order_id   = oi.order_id
    WHERE o.status = 'completed'
    GROUP BY p.product_id, p.product_name, p.category
),
ranked AS (
    SELECT
        *,
        SUM(revenue) OVER ()                                 AS total_revenue,
        SUM(revenue) OVER (ORDER BY revenue DESC
            ROWS UNBOUNDED PRECEDING)                        AS cumulative_rev,
        ROW_NUMBER() OVER (ORDER BY revenue DESC)            AS rank_num,
        COUNT(*) OVER ()                                     AS total_products
    FROM product_rev
)
SELECT
    product_id,
    product_name,
    category,
    revenue,
    ROUND(cumulative_rev / total_revenue * 100, 1)           AS cum_rev_pct,
    ROUND(rank_num * 100.0 / total_products, 1)              AS cum_product_pct,
    CASE
        WHEN cumulative_rev / total_revenue <= 0.80 THEN 'Top 80% Revenue'
        ELSE 'Long Tail'
    END                                                      AS pareto_class
FROM ranked
ORDER BY rank_num;


-- ─── 4.6  Margin Analysis by Subcategory ────────────────────
SELECT
    p.category,
    p.subcategory,
    SUM(oi.quantity)                                          AS units_sold,
    ROUND(SUM(oi.line_total), 2)                             AS revenue,
    ROUND(SUM(p.unit_cost * oi.quantity), 2)                  AS total_cost,
    ROUND(SUM(oi.line_total - p.unit_cost * oi.quantity), 2)  AS gross_profit,
    ROUND(
        (SUM(oi.line_total) - SUM(p.unit_cost * oi.quantity))
        / NULLIF(SUM(oi.line_total), 0) * 100, 1
    )                                                        AS margin_pct,
    RANK() OVER (
        PARTITION BY p.category
        ORDER BY SUM(oi.line_total - p.unit_cost * oi.quantity) DESC
    )                                                        AS profit_rank_in_cat
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
JOIN orders o   ON o.order_id   = oi.order_id
WHERE o.status = 'completed'
GROUP BY p.category, p.subcategory
ORDER BY p.category, gross_profit DESC;
