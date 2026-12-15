import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;

import org.testng.Assert;
import org.testng.annotations.AfterClass;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

/**
 * Database validation from Java with JDBC and TestNG - the same checks
 * as the pytest suite, for teams whose test stack is Java based.
 *
 * <p>Point DB_URL / DB_USER / DB_PASSWORD at any JDBC-accessible database
 * loaded with sql/schema.sql and sql/seed_data.sql, and add your vendor's
 * JDBC driver plus TestNG to the classpath. Credentials come from the
 * environment, never from source code.</p>
 */
public class DbValidationTest {

    private Connection connection;

    @BeforeClass
    public void connect() throws SQLException {
        String url = requiredEnv("DB_URL");
        String user = System.getenv().getOrDefault("DB_USER", "");
        String password = System.getenv().getOrDefault("DB_PASSWORD", "");
        connection = DriverManager.getConnection(url, user, password);
    }

    @AfterClass(alwaysRun = true)
    public void disconnect() throws SQLException {
        if (connection != null) {
            connection.close();
        }
    }

    /** Connection/query helper: run SQL expected to return a single number. */
    private long queryLong(String sql) throws SQLException {
        try (Statement statement = connection.createStatement();
             ResultSet result = statement.executeQuery(sql)) {
            Assert.assertTrue(result.next(), "Query returned no rows: " + sql);
            return result.getLong(1);
        }
    }

    /** Parameterized variant - always bind values, never concatenate them. */
    private long queryLong(String sql, Object... parameters) throws SQLException {
        try (PreparedStatement statement = connection.prepareStatement(sql)) {
            for (int i = 0; i < parameters.length; i++) {
                statement.setObject(i + 1, parameters[i]);
            }
            try (ResultSet result = statement.executeQuery()) {
                Assert.assertTrue(result.next(), "Query returned no rows: " + sql);
                return result.getLong(1);
            }
        }
    }

    @Test
    public void noOrphanOrders() throws SQLException {
        long orphans = queryLong(
            "SELECT COUNT(*) FROM orders o "
            + "LEFT JOIN customers c ON c.id = o.customer_id "
            + "WHERE c.id IS NULL");
        Assert.assertEquals(orphans, 0L, "Orders without a customer");
    }

    @Test
    public void noDuplicateCustomerEmails() throws SQLException {
        long duplicates = queryLong(
            "SELECT COUNT(*) FROM ("
            + "SELECT email FROM customers GROUP BY email "
            + "HAVING COUNT(*) > 1) dup");
        Assert.assertEquals(duplicates, 0L, "Duplicate customer emails");
    }

    @Test
    public void orderTotalsMatchLineItems() throws SQLException {
        long mismatches = queryLong(
            "SELECT COUNT(*) FROM ("
            + "SELECT o.id FROM orders o "
            + "JOIN order_items i ON i.order_id = o.id "
            + "GROUP BY o.id, o.total_amount "
            + "HAVING ROUND(o.total_amount, 2) "
            + "<> ROUND(SUM(i.quantity * i.unit_price), 2)) bad");
        Assert.assertEquals(mismatches, 0L, "Order totals disagree with items");
    }

    @Test
    public void paidOrdersHaveSuccessfulPayment() throws SQLException {
        long violations = queryLong(
            "SELECT COUNT(*) FROM orders o "
            + "LEFT JOIN payments p ON p.order_id = o.id "
            + "AND p.status = ? "
            + "WHERE o.status IN (?, ?) AND p.id IS NULL",
            "succeeded", "paid", "shipped");
        Assert.assertEquals(violations, 0L, "Paid/shipped orders unpaid");
    }

    @Test
    public void etlSourceAndTargetReconcile() throws SQLException {
        long sourceCount = queryLong("SELECT COUNT(*) FROM etl_source_orders");
        long targetCount = queryLong("SELECT COUNT(*) FROM etl_target_orders");
        Assert.assertEquals(targetCount, sourceCount,
            "ETL row counts differ between source and target");

        long missing = queryLong(
            "SELECT COUNT(*) FROM etl_source_orders s "
            + "LEFT JOIN etl_target_orders t ON t.order_id = s.order_id "
            + "WHERE t.order_id IS NULL");
        Assert.assertEquals(missing, 0L, "Records missing from ETL target");
    }

    private static String requiredEnv(String name) {
        String value = System.getenv(name);
        if (value == null || value.isBlank()) {
            throw new IllegalStateException("Set the " + name + " environment variable");
        }
        return value;
    }
}
