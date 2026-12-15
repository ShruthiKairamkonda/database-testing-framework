"""Schema validation: tables, columns, keys, and constraint enforcement.

On a vendor database these checks read the information schema; here they
use SQLite PRAGMAs, which expose the same metadata.
"""

import sqlite3

import pytest

EXPECTED_TABLES = {
    "customers",
    "orders",
    "order_items",
    "payments",
    "etl_source_orders",
    "etl_target_orders",
}

EXPECTED_COLUMNS = {
    "customers": {"id", "email", "full_name", "status", "created_at"},
    "orders": {"id", "customer_id", "status", "total_amount", "ordered_at"},
    "order_items": {"id", "order_id", "product_name", "quantity", "unit_price"},
    "payments": {"id", "order_id", "amount", "status", "method", "paid_at"},
}


def table_info(db, table):
    return {row["name"]: row for row in db.execute(f"PRAGMA table_info({table})")}


def test_expected_tables_exist(db):
    rows = db.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    assert {row["name"] for row in rows} == EXPECTED_TABLES


@pytest.mark.parametrize("table", sorted(EXPECTED_COLUMNS))
def test_expected_columns_exist(db, table):
    assert set(table_info(db, table)) == EXPECTED_COLUMNS[table]


@pytest.mark.parametrize("table", sorted(EXPECTED_COLUMNS))
def test_each_table_has_primary_key(db, table):
    primary_keys = [name for name, row in table_info(db, table).items() if row["pk"]]
    assert primary_keys == ["id"]


def test_foreign_keys_are_declared(db):
    expected = {
        "orders": {("customer_id", "customers")},
        "order_items": {("order_id", "orders")},
        "payments": {("order_id", "orders")},
    }
    for table, relationships in expected.items():
        rows = db.execute(f"PRAGMA foreign_key_list({table})").fetchall()
        actual = {(row["from"], row["table"]) for row in rows}
        assert actual == relationships


def test_required_columns_are_not_null(db):
    for table, column in [
        ("customers", "email"),
        ("orders", "customer_id"),
        ("order_items", "quantity"),
        ("payments", "amount"),
    ]:
        assert table_info(db, table)[column]["notnull"] == 1


def test_not_null_constraint_is_enforced(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO customers (email, full_name, created_at) "
            "VALUES (NULL, 'No Email', '2026-01-01')"
        )


def test_unique_email_constraint_is_enforced(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO customers (email, full_name, created_at) "
            "VALUES ('alice@example.com', 'Alice Again', '2026-01-01')"
        )


def test_check_constraints_are_enforced(db):
    bad_inserts = [
        # Unknown customer status.
        "INSERT INTO customers (email, full_name, status, created_at) "
        "VALUES ('x@example.com', 'X', 'unknown', '2026-01-01')",
        # Negative order total.
        "INSERT INTO orders (customer_id, status, total_amount, ordered_at) "
        "VALUES (1, 'pending', -1, '2026-01-01')",
        # Non-positive quantity.
        "INSERT INTO order_items (order_id, product_name, quantity, unit_price) "
        "VALUES (1, 'Freebie', 0, 1.00)",
        # Unknown payment status.
        "INSERT INTO payments (order_id, amount, status, method) "
        "VALUES (1, 1.00, 'unknown', 'card')",
    ]
    for statement in bad_inserts:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(statement)
        db.rollback()


def test_foreign_key_constraint_is_enforced(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO orders (customer_id, status, total_amount, ordered_at) "
            "VALUES (9999, 'pending', 10.00, '2026-01-01')"
        )
