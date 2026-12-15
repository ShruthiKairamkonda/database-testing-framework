# Database Testing Framework

[![CI](https://github.com/ShruthiKairamkonda/database-testing-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/ShruthiKairamkonda/database-testing-framework/actions/workflows/ci.yml)

A clean-room showcase of database test automation: SQL validation, data integrity checks, business-rule (stored procedure style) testing, and ETL source-to-target reconciliation. It uses a small sample e-commerce schema and runs anywhere with Python and SQLite - no external database or proprietary data is involved.

## What database test automation covers

- **Schema validation** - expected tables and columns exist; primary keys, foreign keys, NOT NULL, UNIQUE, and CHECK constraints are defined and actually enforced.
- **Data integrity / referential checks** - orphan-record queries (child rows with no parent), duplicate detection, and foreign-key violation checks that must return zero rows on healthy data.
- **Stored procedure / business-rule testing** - the rules a procedure or application is supposed to uphold are asserted directly in SQL: order totals equal the sum of their line items, paid orders have a successful payment for the full amount, cancelled orders have no successful payment, and report/aggregation queries return the expected results. Against a database with stored procedures, the same assertions wrap the procedure call and validate its output and side effects.
- **ETL source-to-target reconciliation** - row counts match between source and target, control totals agree, checksums over ordered rows match, and missing or extra records are detected with anti-joins in both directions.
- **Data quality rules** - allowed status values, non-negative amounts, positive quantities, and unique natural keys such as customer email.

Negative tests create intentionally inconsistent rows inside the test itself (for example, an orphan order with foreign-key enforcement temporarily off) and assert that the validation query catches them. The seed data stays clean.

## Project structure

```text
.
|-- .github/workflows/ci.yml       # GitHub Actions: runs pytest on push
|-- java/DbValidationTest.java     # JDBC + TestNG example of the same checks
|-- sql/schema.sql                 # Sample tables, keys, and constraints
|-- sql/seed_data.sql              # Small, clean sample dataset
|-- tests/conftest.py              # Builds a fresh in-memory database per test
|-- tests/test_schema.py           # Tables, columns, keys, constraints
|-- tests/test_data_integrity.py   # Orphans, duplicates, referential checks
|-- tests/test_business_rules.py   # Totals, payment rules, aggregations
|-- tests/test_etl_reconciliation.py # Counts, checksums, missing/extra rows
`-- requirements.txt
```

## How to run

```bash
pip install -r requirements.txt
pytest -q
```

Each test gets a fresh in-memory SQLite database built from sql/schema.sql and sql/seed_data.sql, so tests are independent and can safely insert bad data to verify that a check detects it.

## Java / JDBC example

java/DbValidationTest.java shows the same validation approach from Java using JDBC and TestNG: a small connection helper plus assertions on query results (orphan counts, duplicate detection, and reconciliation totals). Point it at any JDBC-accessible database with the sample schema by setting the DB_URL, DB_USER, and DB_PASSWORD environment variables and adding your database vendor's JDBC driver and TestNG to the classpath.

## Adapting this to a real database

The queries are written in standard SQL and port directly to PostgreSQL, MySQL, SQL Server, or Oracle. In a real project the fixture would connect to a test environment (or a containerized database) instead of SQLite, schema checks would read the vendor's information schema, and stored procedure tests would call the procedure and assert on its result set and table state.
