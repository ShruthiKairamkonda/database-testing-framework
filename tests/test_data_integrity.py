"""Data integrity: orphan records, duplicates, referential checks.

Each validation query is written so that healthy data returns zero
violations. Negative tests insert a bad row (with foreign-key enforcement
temporarily off, simulating a broken load) and assert the query catches it.
"""

import pytest

from conftest import scalar

ORPHAN_QUERIES = {
    "orders without a customer": """
        SELECT COUNT(*) FROM orders o
        LEFT JOIN customers c ON c.id = o.customer_id
        WHERE c.id IS NULL
    """,
    "order items without an order": """
        SELECT COUNT(*) FROM order_items i
        LEFT JOIN orders o ON o.id = i.order_id
        WHERE o.id IS NULL
    """,
    "payments without an order": """
        SELECT COUNT(*) FROM payments p
        LEFT JOIN orders o ON o.id = p.order_id
        WHERE o.id IS NULL
    """,
}


@pytest.mark.parametrize("check", sorted(ORPHAN_QUERIES))
def test_no_orphan_records(db, check):
    assert scalar(db, ORPHAN_QUERIES[check]) == 0


def test_foreign_key_check_reports_no_violations(db):
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_no_duplicate_customer_emails(db):
    duplicates = db.execute(
        "SELECT email, COUNT(*) AS n FROM customers "
        "GROUP BY email HAVING n > 1"
    ).fetchall()
    assert duplicates == []


def test_no_duplicate_line_items_per_order(db):
    duplicates = db.execute(
        "SELECT order_id, product_name, COUNT(*) AS n FROM order_items "
        "GROUP BY order_id, product_name HAVING n > 1"
    ).fetchall()
    assert duplicates == []


def test_no_duplicate_successful_payments_per_order(db):
    duplicates = db.execute(
        "SELECT order_id, COUNT(*) AS n FROM payments "
        "WHERE status = 'succeeded' GROUP BY order_id HAVING n > 1"
    ).fetchall()
    assert duplicates == []


def test_every_order_has_at_least_one_item(db):
    orders_without_items = scalar(
        db,
        "SELECT COUNT(*) FROM orders o "
        "LEFT JOIN order_items i ON i.order_id = o.id WHERE i.id IS NULL",
    )
    assert orders_without_items == 0


def test_orphan_query_catches_a_broken_load(db):
    """Negative test: an orphan inserted by a bad load must be detected."""
    db.execute("PRAGMA foreign_keys = OFF")
    db.execute(
        "INSERT INTO orders (customer_id, status, total_amount, ordered_at) "
        "VALUES (9999, 'pending', 10.00, '2026-03-09')"
    )
    assert scalar(db, ORPHAN_QUERIES["orders without a customer"]) == 1
    violations = db.execute("PRAGMA foreign_key_check").fetchall()
    assert len(violations) == 1


def test_data_quality_rules_hold(db):
    """No blank emails, no negative money, no non-positive quantities."""
    assert scalar(db, "SELECT COUNT(*) FROM customers WHERE TRIM(email) = ''") == 0
    assert scalar(db, "SELECT COUNT(*) FROM orders WHERE total_amount < 0") == 0
    assert scalar(db, "SELECT COUNT(*) FROM payments WHERE amount <= 0") == 0
    assert scalar(db, "SELECT COUNT(*) FROM order_items WHERE quantity <= 0") == 0
