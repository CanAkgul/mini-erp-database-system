"""MySQL access. Everything here uses the read-only account."""
from datetime import date, datetime, time as clock_time, timedelta
from decimal import Decimal

import mysql.connector
from mysql.connector import Error as MySQLError

MAX_ROWS = 1000          # rows shown in the results table
MAX_QUERY_MS = 15000     # MySQL stops a SELECT that runs longer than this


class Database:
    def __init__(self, host, port, user, password, name):
        self.settings = {
            "host": host, "port": port, "user": user, "password": password,
            "database": name, "connection_timeout": 5,
        }

    def _connect(self):
        return mysql.connector.connect(**self.settings)

    def _rows(self, sql):
        """Run one of the application's own metadata queries."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            connection.close()

    def schema(self):
        """CREATE TABLE statements of all tables, given to the agent."""
        names = [row[0] for row in
                 self._rows("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")]
        return "\n\n".join(
            self._rows(f"SHOW CREATE TABLE `{name}`")[0][1] for name in names)

    def tables(self):
        """Table and column names for the side panel."""
        tables = {}
        for table, column, key in self._rows(
                "SELECT TABLE_NAME, COLUMN_NAME, COLUMN_KEY "
                "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() "
                "ORDER BY TABLE_NAME, ORDINAL_POSITION"):
            tables.setdefault(table, []).append(
                {"name": column, "primary": as_text(key) == "PRI"})
        return [{"name": name, "columns": columns} for name, columns in tables.items()]

    def is_read_only(self):
        """True if the account has no other privilege than SELECT."""
        grants = [as_text(row[0]) for row in self._rows("SHOW GRANTS")]
        return all(grant.startswith(("GRANT USAGE ON ", "GRANT SELECT ON "))
                   and "WITH GRANT OPTION" not in grant for grant in grants)

    def run_select(self, sql):
        """Execute a checked SELECT and return its column names and rows."""
        connection = self._connect()
        try:
            cursor = connection.cursor()
            cursor.execute(f"SET SESSION max_execution_time = {MAX_QUERY_MS}")
            # Second safety layer: MySQL itself refuses writes in this transaction.
            cursor.execute("START TRANSACTION READ ONLY")
            cursor.execute(sql)
            columns = list(cursor.column_names)
            rows = cursor.fetchmany(MAX_ROWS + 1)
            return {
                "columns": columns,
                "rows": [[to_json(value) for value in row] for row in rows[:MAX_ROWS]],
                "truncated": len(rows) > MAX_ROWS,
            }
        finally:
            try:
                connection.close()
            except MySQLError:
                pass  # unread rows of a truncated result; the connection is dropped


def as_text(value):
    return value.decode("utf-8", "replace") if isinstance(value, (bytes, bytearray)) else value


def to_json(value):
    """Convert a MySQL value into something JSON can carry."""
    if isinstance(value, Decimal):
        return format(value, "f")  # str() would show a zero as 0E-8
    if isinstance(value, (date, datetime, clock_time, timedelta)):
        return str(value)
    if isinstance(value, (set, frozenset)):
        return ",".join(sorted(value))
    return as_text(value)
