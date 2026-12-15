"""Shared fixtures: every test gets a fresh in-memory database built
from sql/schema.sql and sql/seed_data.sql, so tests stay independent
and negative tests can insert bad data without affecting other tests.
"""

import sqlite3
from pathlib import Path

import pytest

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


@pytest.fixture()
def db():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript((SQL_DIR / "schema.sql").read_text())
    connection.executescript((SQL_DIR / "seed_data.sql").read_text())
    yield connection
    connection.close()


def scalar(connection, query, parameters=()):
    """Run a query expected to return a single value and return it."""
    return connection.execute(query, parameters).fetchone()[0]
