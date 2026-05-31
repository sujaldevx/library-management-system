"""
src/database_manager.py
=======================
Handles all MySQL database connectivity and query execution.
Uses the context-manager pattern for safe connection handling.
"""

import mysql.connector
from mysql.connector import Error as MySQLError
import sys
import os

# Allow running from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import DB_CONFIG


class DatabaseManager:
    """
    Manages MySQL database connections and provides a clean
    interface for executing queries and fetching results.

    Usage:
        db = DatabaseManager()
        results = db.fetch_all("SELECT * FROM books WHERE category = %s", ("Programming",))
    """

    def __init__(self):
        self._connection = None
        self._cursor     = None

    # ------------------------------------------------------------------
    # Connection Management
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        """
        Establish a database connection.
        Returns True on success, False on failure.
        """
        try:
            self._connection = mysql.connector.connect(**DB_CONFIG)
            self._cursor = self._connection.cursor(dictionary=True)
            return True
        except MySQLError as e:
            print(f"\n[DB ERROR] Could not connect to database: {e}")
            print("  → Check your DB_CONFIG in config/settings.py")
            return False

    def disconnect(self):
        """Safely close cursor and connection."""
        try:
            if self._cursor:
                self._cursor.close()
            if self._connection and self._connection.is_connected():
                self._connection.close()
        except MySQLError:
            pass

    def is_connected(self) -> bool:
        """Return True if the connection is active."""
        return (
            self._connection is not None
            and self._connection.is_connected()
        )

    # ------------------------------------------------------------------
    # Query Execution
    # ------------------------------------------------------------------

    def execute(self, query: str, params: tuple = None) -> bool:
        """
        Execute a DML query (INSERT / UPDATE / DELETE).
        Commits on success, rolls back on error.
        Returns True on success.
        """
        try:
            self._cursor.execute(query, params or ())
            self._connection.commit()
            return True
        except MySQLError as e:
            self._connection.rollback()
            print(f"\n[DB ERROR] Query failed: {e}")
            return False

    def fetch_one(self, query: str, params: tuple = None) -> dict | None:
        """Execute a SELECT and return the first row as a dict, or None."""
        try:
            self._cursor.execute(query, params or ())
            return self._cursor.fetchone()
        except MySQLError as e:
            print(f"\n[DB ERROR] Fetch failed: {e}")
            return None

    def fetch_all(self, query: str, params: tuple = None) -> list[dict]:
        """Execute a SELECT and return all rows as a list of dicts."""
        try:
            self._cursor.execute(query, params or ())
            return self._cursor.fetchall() or []
        except MySQLError as e:
            print(f"\n[DB ERROR] Fetch failed: {e}")
            return []

    def get_last_insert_id(self) -> int | None:
        """Return the AUTO_INCREMENT id of the last INSERT."""
        return self._cursor.lastrowid if self._cursor else None

    def get_row_count(self) -> int:
        """Return the number of rows affected by the last query."""
        return self._cursor.rowcount if self._cursor else 0

    # ------------------------------------------------------------------
    # Context Manager Support  (with DatabaseManager() as db: ...)
    # ------------------------------------------------------------------

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        return False   # Do not suppress exceptions
