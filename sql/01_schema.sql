-- ============================================================
-- E-Commerce Analytics  ·  Schema Definition
-- ============================================================
-- This file documents the relational schema.
-- Tables are auto-created by data/generate_data.py via pandas
-- .to_sql(), so this DDL is for reference & documentation.
-- ============================================================

-- 1. CUSTOMERS ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS customers (
    customer_id         INTEGER PRIMARY KEY,
    first_name          TEXT    NOT NULL,
    last_name           TEXT    NOT NULL,
    email               TEXT    NOT NULL,
    city                TEXT    NOT NULL,
    state               TEXT    NOT NULL,
    signup_date         TEXT    NOT NULL,   -- ISO 8601 (YYYY-MM-DD)
    acquisition_channel TEXT    NOT NULL,
    age                 INTEGER NOT NULL
);

-- 2. PRODUCTS ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    product_id   INTEGER PRIMARY KEY,
    product_name TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    subcategory  TEXT    NOT NULL,
    unit_price   REAL    NOT NULL,
    unit_cost    REAL    NOT NULL
);

-- 3. ORDERS ───────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    order_id        INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers(customer_id),
    order_date      TEXT    NOT NULL,   -- ISO 8601
    status          TEXT    NOT NULL,   -- completed | shipped | processing | cancelled | refunded
    total_amount    REAL    NOT NULL,
    discount_amount REAL    NOT NULL
);

-- 4. ORDER ITEMS ──────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INTEGER PRIMARY KEY,
    order_id      INTEGER NOT NULL REFERENCES orders(order_id),
    product_id    INTEGER NOT NULL REFERENCES products(product_id),
    quantity      INTEGER NOT NULL,
    unit_price    REAL    NOT NULL,
    discount_pct  REAL    NOT NULL,
    line_total    REAL    NOT NULL
);

-- 5. WEB EVENTS ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS web_events (
    event_id    INTEGER PRIMARY KEY,
    session_id  INTEGER NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    event_type  TEXT    NOT NULL,   -- page_view | product_view | add_to_cart | begin_checkout | purchase
    event_date  TEXT    NOT NULL,
    page_url    TEXT    NOT NULL
);

-- ── Performance Indexes ──────────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_orders_customer  ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_date      ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_status    ON orders(status);
CREATE INDEX IF NOT EXISTS idx_items_order      ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_items_product    ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_events_customer  ON web_events(customer_id);
CREATE INDEX IF NOT EXISTS idx_events_session   ON web_events(session_id);
CREATE INDEX IF NOT EXISTS idx_events_date      ON web_events(event_date);
