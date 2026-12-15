-- Sample e-commerce schema used by the database tests.
-- Clean-room demo schema with invented data only; standard SQL so the
-- same checks port to PostgreSQL, MySQL, SQL Server, or Oracle.

CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive')),
    created_at TEXT NOT NULL
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (id),
    status TEXT NOT NULL
        CHECK (status IN ('pending', 'paid', 'shipped', 'cancelled')),
    total_amount REAL NOT NULL CHECK (total_amount >= 0),
    ordered_at TEXT NOT NULL
);

CREATE TABLE order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (id),
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL NOT NULL CHECK (unit_price >= 0),
    UNIQUE (order_id, product_name)
);

CREATE TABLE payments (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (id),
    amount REAL NOT NULL CHECK (amount > 0),
    status TEXT NOT NULL
        CHECK (status IN ('pending', 'succeeded', 'failed', 'refunded')),
    method TEXT NOT NULL,
    paid_at TEXT
);

-- ETL reconciliation demo: the same order extract lands in a source
-- (staging) table and is loaded into a target (warehouse) table.
-- Reconciliation tests assert the two agree.
CREATE TABLE etl_source_orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    total_amount REAL NOT NULL
);

CREATE TABLE etl_target_orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    total_amount REAL NOT NULL
);
