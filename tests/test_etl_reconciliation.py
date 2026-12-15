"""ETL source-to-target reconciliation.

The seed loads the same orders into etl_source_orders (staging) and
etl_target_orders (warehouse). A correct load keeps row counts, control
totals, and row-by-row content identical; these tests prove each check
and show that missing, extra, or changed records are detected.
"""

import hashlib

from conftest import scalar


def checksum(db, table):
    """Hash the ordered contents of a table for source/target comparison."""
    rows = db.execute(
        f"SELECT order_id, customer_id, status, total_amount "
        f"FROM {table} ORDER BY order_id"
    ).fetchall()
    digest = hashlib.sha256()
    for row in rows:
        digest.update(repr(tuple(row)).encode())
    return digest.hexdigest()


def missing_in_target(db):
    return [row[0] for row in db.execute(
        """
        SELECT s.order_id FROM etl_source_orders s
        LEFT JOIN etl_target_orders t ON t.order_id = s.order_id
        WHERE t.order_id IS NULL ORDER BY s.order_id
        """
    )]


def extra_in_target(db):
    return [row[0] for row in db.execute(
        """
        SELECT t.order_id FROM etl_target_orders t
        LEFT JOIN etl_source_orders s ON s.order_id = t.order_id
        WHERE s.order_id IS NULL ORDER BY t.order_id
        """
    )]


def test_row_counts_match(db):
    source = scalar(db, "SELECT COUNT(*) FROM etl_source_orders")
    target = scalar(db, "SELECT COUNT(*) FROM etl_target_orders")
    assert source == target
    assert source > 0


def test_control_totals_match(db):
    source = scalar(
        db, "SELECT ROUND(SUM(total_amount), 2) FROM etl_source_orders")
    target = scalar(
        db, "SELECT ROUND(SUM(total_amount), 2) FROM etl_target_orders")
    assert source == target


def test_checksums_match(db):
    assert checksum(db, "etl_source_orders") == checksum(db, "etl_target_orders")


def test_no_missing_or_extra_records(db):
    assert missing_in_target(db) == []
    assert extra_in_target(db) == []


def test_no_changed_records(db):
    changed = db.execute(
        """
        SELECT s.order_id
        FROM etl_source_orders s
        JOIN etl_target_orders t ON t.order_id = s.order_id
        WHERE s.customer_id != t.customer_id
           OR s.status != t.status
           OR ROUND(s.total_amount, 2) != ROUND(t.total_amount, 2)
        """
    ).fetchall()
    assert changed == []


def test_no_duplicate_keys_in_target(db):
    duplicates = db.execute(
        "SELECT order_id, COUNT(*) AS n FROM etl_target_orders "
        "GROUP BY order_id HAVING n > 1"
    ).fetchall()
    assert duplicates == []


def test_missing_record_is_detected(db):
    """Negative test: a row dropped by the load must be reported."""
    db.execute("DELETE FROM etl_target_orders WHERE order_id = 2")
    assert missing_in_target(db) == [2]
    assert scalar(db, "SELECT COUNT(*) FROM etl_source_orders") != scalar(
        db, "SELECT COUNT(*) FROM etl_target_orders")
    assert checksum(db, "etl_source_orders") != checksum(db, "etl_target_orders")


def test_extra_record_is_detected(db):
    """Negative test: a row loaded twice / not in source must be reported."""
    db.execute(
        "INSERT INTO etl_target_orders "
        "(order_id, customer_id, status, total_amount) "
        "VALUES (9999, 1, 'paid', 10.00)"
    )
    assert extra_in_target(db) == [9999]


def test_changed_record_is_detected_by_checksum(db):
    """Negative test: same counts, different content - checksum catches it."""
    db.execute(
        "UPDATE etl_target_orders SET total_amount = 0.01 WHERE order_id = 1")
    assert scalar(db, "SELECT COUNT(*) FROM etl_source_orders") == scalar(
        db, "SELECT COUNT(*) FROM etl_target_orders")
    assert checksum(db, "etl_source_orders") != checksum(db, "etl_target_orders")
