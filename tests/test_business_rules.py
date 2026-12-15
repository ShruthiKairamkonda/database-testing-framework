"""Business-rule testing: the assertions a stored procedure or the
application must uphold, validated directly against table state.

Against a database with stored procedures, the same tests call the
procedure first (for example, a checkout or payment procedure) and then
run these validation queries on the resulting data.
"""

from conftest import scalar


def test_order_totals_match_line_items(db):
    mismatches = db.execute(
        """
        SELECT o.id, o.total_amount,
               ROUND(SUM(i.quantity * i.unit_price), 2) AS items_total
        FROM orders o
        JOIN order_items i ON i.order_id = o.id
        GROUP BY o.id, o.total_amount
        HAVING ROUND(o.total_amount, 2) != items_total
        """
    ).fetchall()
    assert mismatches == []


def test_total_mismatch_query_catches_bad_data(db):
    """Negative test: corrupting a total must be detected."""
    db.execute("UPDATE orders SET total_amount = 1.00 WHERE id = 1")
    mismatches = scalar(
        db,
        """
        SELECT COUNT(*) FROM (
            SELECT o.id
            FROM orders o
            JOIN order_items i ON i.order_id = o.id
            GROUP BY o.id, o.total_amount
            HAVING ROUND(o.total_amount, 2)
                   != ROUND(SUM(i.quantity * i.unit_price), 2)
        )
        """,
    )
    assert mismatches == 1


def test_paid_and_shipped_orders_have_successful_payment_in_full(db):
    violations = db.execute(
        """
        SELECT o.id, o.status, o.total_amount
        FROM orders o
        LEFT JOIN payments p
               ON p.order_id = o.id AND p.status = 'succeeded'
        WHERE o.status IN ('paid', 'shipped')
          AND (p.id IS NULL OR ROUND(p.amount, 2) != ROUND(o.total_amount, 2))
        """
    ).fetchall()
    assert violations == []


def test_cancelled_orders_have_no_successful_payment(db):
    violations = scalar(
        db,
        """
        SELECT COUNT(*) FROM orders o
        JOIN payments p ON p.order_id = o.id
        WHERE o.status = 'cancelled' AND p.status = 'succeeded'
        """,
    )
    assert violations == 0


def test_successful_payments_have_a_paid_date(db):
    violations = scalar(
        db,
        "SELECT COUNT(*) FROM payments "
        "WHERE status = 'succeeded' AND paid_at IS NULL",
    )
    assert violations == 0


def test_revenue_report_by_status(db):
    """Aggregation/report query validation against the sample data."""
    rows = db.execute(
        """
        SELECT status, ROUND(SUM(total_amount), 2) AS revenue
        FROM orders
        WHERE status IN ('paid', 'shipped')
        GROUP BY status
        ORDER BY status
        """
    ).fetchall()
    assert [(row["status"], row["revenue"]) for row in rows] == [
        ("paid", 59.98),
        ("shipped", 15.50),
    ]


def test_customer_spend_report(db):
    rows = db.execute(
        """
        SELECT c.email, ROUND(SUM(o.total_amount), 2) AS spend
        FROM customers c
        JOIN orders o ON o.customer_id = c.id
        WHERE o.status IN ('paid', 'shipped')
        GROUP BY c.email
        ORDER BY spend DESC
        """
    ).fetchall()
    assert [(row["email"], row["spend"]) for row in rows] == [
        ("alice@example.com", 75.48),
    ]


def test_top_product_by_quantity_report(db):
    row = db.execute(
        """
        SELECT product_name, SUM(quantity) AS units
        FROM order_items
        GROUP BY product_name
        ORDER BY units DESC, product_name
        LIMIT 1
        """
    ).fetchone()
    assert (row["product_name"], row["units"]) == ("Desk lamp", 3)
