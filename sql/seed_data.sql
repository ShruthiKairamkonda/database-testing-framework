-- Small, clean sample dataset. Negative tests insert their own bad rows
-- inside the test so this seed always represents healthy data.

INSERT INTO customers (id, email, full_name, status, created_at) VALUES
    (1, 'alice@example.com', 'Alice Example', 'active', '2026-01-05'),
    (2, 'bob@example.com', 'Bob Example', 'active', '2026-01-12'),
    (3, 'carol@example.com', 'Carol Example', 'inactive', '2026-02-01');

INSERT INTO orders (id, customer_id, status, total_amount, ordered_at) VALUES
    (1, 1, 'paid', 59.98, '2026-03-01'),
    (2, 1, 'shipped', 15.50, '2026-03-04'),
    (3, 2, 'cancelled', 9.99, '2026-03-06'),
    (4, 2, 'pending', 24.00, '2026-03-08');

INSERT INTO order_items (id, order_id, product_name, quantity, unit_price) VALUES
    (1, 1, 'Notebook', 2, 19.99),
    (2, 1, 'Pen set', 1, 20.00),
    (3, 2, 'Mug', 1, 15.50),
    (4, 3, 'Sticker pack', 1, 9.99),
    (5, 4, 'Desk lamp', 3, 8.00);

INSERT INTO payments (id, order_id, amount, status, method, paid_at) VALUES
    (1, 1, 59.98, 'succeeded', 'card', '2026-03-01'),
    (2, 2, 15.50, 'succeeded', 'card', '2026-03-04'),
    (3, 4, 24.00, 'pending', 'card', NULL);

-- ETL demo tables start in sync; reconciliation tests then break a copy
-- to prove missing/extra record detection works.
INSERT INTO etl_source_orders (order_id, customer_id, status, total_amount)
SELECT id, customer_id, status, total_amount FROM orders;

INSERT INTO etl_target_orders (order_id, customer_id, status, total_amount)
SELECT id, customer_id, status, total_amount FROM orders;
