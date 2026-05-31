"""
src/reports.py
==============
Reports class — generates all library analytics and reports:
  - Currently issued books
  - Overdue books with fines
  - Most borrowed books
  - Inventory statistics
"""

from datetime import date
from src.database_manager import DatabaseManager
from src.utils import print_table, print_info, print_header
from config.settings import DATE_FORMAT


class Reports:
    """
    Provides read-only analytical reports for library administration.
    All queries use the database views defined in schema.sql where possible.
    """

    def __init__(self, db: DatabaseManager):
        self.db = db

    # ------------------------------------------------------------------
    # REPORT 1: Currently Issued Books
    # ------------------------------------------------------------------

    def report_issued_books(self):
        """List all books that are currently issued and not returned."""
        print_header("REPORT: BOOKS CURRENTLY ISSUED")

        rows = self.db.fetch_all("""
            SELECT
                t.transaction_id,
                s.full_name      AS student_name,
                s.department,
                b.title,
                b.isbn,
                t.issue_date,
                t.due_date,
                DATEDIFF(CURDATE(), t.due_date) AS days_overdue
            FROM transactions t
            JOIN students s ON t.student_id = s.student_id
            JOIN books    b ON t.book_id    = b.book_id
            WHERE t.return_date IS NULL
            ORDER BY t.due_date
        """)

        if not rows:
            print_info("No books are currently issued.")
            return

        headers = ["Txn ID", "Student", "Dept", "Book Title", "ISBN", "Issued", "Due", "Late Days"]
        data = [
            [r["transaction_id"],
             r["student_name"][:22],
             (r["department"] or "-")[:14],
             r["title"][:30],
             r["isbn"],
             r["issue_date"],
             r["due_date"],
             max(r["days_overdue"], 0)]
            for r in rows
        ]
        print_table(headers, data, f"Total: {len(rows)} book(s) currently out")

    # ------------------------------------------------------------------
    # REPORT 2: Overdue Books
    # ------------------------------------------------------------------

    def report_overdue_books(self):
        """List all overdue books with calculated fines."""
        print_header("REPORT: OVERDUE BOOKS")

        rows = self.db.fetch_all("""
            SELECT
                t.transaction_id,
                s.student_id,
                s.full_name,
                s.email,
                b.title,
                t.issue_date,
                t.due_date,
                DATEDIFF(CURDATE(), t.due_date)            AS days_overdue,
                LEAST(
                    DATEDIFF(CURDATE(), t.due_date) * fc.fine_per_day,
                    fc.max_fine
                )                                          AS estimated_fine
            FROM transactions t
            JOIN students   s  ON t.student_id = s.student_id
            JOIN books      b  ON t.book_id    = b.book_id
            JOIN fine_config fc ON 1=1
            WHERE t.return_date IS NULL
              AND t.due_date < CURDATE()
            ORDER BY days_overdue DESC
        """)

        if not rows:
            print_info("Great news! No overdue books at the moment.")
            return

        headers = ["Txn", "Stud ID", "Student Name", "Book Title", "Due Date", "Days Late", "Est. Fine (₹)"]
        data = [
            [r["transaction_id"],
             r["student_id"],
             r["full_name"][:22],
             r["title"][:30],
             r["due_date"],
             r["days_overdue"],
             f"{float(r['estimated_fine']):.2f}"]
            for r in rows
        ]
        total_fine = sum(float(r["estimated_fine"]) for r in rows)
        print_table(headers, data, f"Overdue: {len(rows)} book(s) | Est. Total Fine: ₹{total_fine:.2f}")

    # ------------------------------------------------------------------
    # REPORT 3: Most Borrowed Books
    # ------------------------------------------------------------------

    def report_most_borrowed(self):
        """Rank books by total number of times borrowed."""
        print_header("REPORT: MOST BORROWED BOOKS")

        rows = self.db.fetch_all("""
            SELECT
                b.book_id,
                b.title,
                b.author,
                b.category,
                COUNT(t.transaction_id) AS borrow_count,
                SUM(CASE WHEN t.return_date IS NULL THEN 1 ELSE 0 END) AS currently_issued
            FROM books b
            LEFT JOIN transactions t ON b.book_id = t.book_id
            GROUP BY b.book_id, b.title, b.author, b.category
            ORDER BY borrow_count DESC
            LIMIT 15
        """)

        if not rows:
            print_info("No transaction data available.")
            return

        headers = ["Rank", "Book ID", "Title", "Author", "Category", "Borrows", "Currently Out"]
        data = [
            [i + 1,
             r["book_id"],
             r["title"][:35],
             r["author"][:22],
             (r["category"] or "-")[:18],
             r["borrow_count"],
             r["currently_issued"]]
            for i, r in enumerate(rows)
        ]
        print_table(headers, data, "Top 15 Most Borrowed Books")

    # ------------------------------------------------------------------
    # REPORT 4: Inventory Statistics
    # ------------------------------------------------------------------

    def report_inventory_stats(self):
        """Display high-level inventory and usage statistics."""
        print_header("REPORT: LIBRARY INVENTORY STATISTICS")

        stats = self.db.fetch_one("""
            SELECT
                COUNT(*)                         AS total_titles,
                SUM(total_copies)                AS total_copies,
                SUM(available_copies)            AS available_copies,
                SUM(total_copies - available_copies) AS issued_copies,
                COUNT(DISTINCT category)         AS categories
            FROM books
        """)

        txn_stats = self.db.fetch_one("""
            SELECT
                COUNT(*)                                             AS total_transactions,
                SUM(CASE WHEN return_date IS NOT NULL THEN 1 ELSE 0 END) AS completed,
                SUM(CASE WHEN return_date IS NULL THEN 1 ELSE 0 END)     AS active,
                SUM(CASE WHEN return_date IS NULL AND due_date < CURDATE()
                          THEN 1 ELSE 0 END)                             AS overdue,
                COALESCE(SUM(fine_amount), 0)                            AS total_fines,
                COALESCE(SUM(CASE WHEN fine_paid=1 THEN fine_amount ELSE 0 END), 0) AS fines_collected
            FROM transactions
        """)

        student_count = self.db.fetch_one("SELECT COUNT(*) AS cnt FROM students")

        print(f"""
  ┌─────────────────────────────────────────────────────────┐
  │                   INVENTORY SUMMARY                     │
  ├─────────────────────────────────────────────────────────┤
  │  Total Book Titles     : {str(stats['total_titles']).rjust(8)}                    │
  │  Total Copies          : {str(stats['total_copies']).rjust(8)}                    │
  │  Available Copies      : {str(stats['available_copies']).rjust(8)}                    │
  │  Issued Copies         : {str(stats['issued_copies']).rjust(8)}                    │
  │  Categories            : {str(stats['categories']).rjust(8)}                    │
  ├─────────────────────────────────────────────────────────┤
  │                 TRANSACTION SUMMARY                     │
  ├─────────────────────────────────────────────────────────┤
  │  Registered Students   : {str(student_count['cnt']).rjust(8)}                    │
  │  Total Transactions    : {str(txn_stats['total_transactions']).rjust(8)}                    │
  │  Active Issues         : {str(txn_stats['active']).rjust(8)}                    │
  │  Completed Returns     : {str(txn_stats['completed']).rjust(8)}                    │
  │  Overdue Books         : {str(txn_stats['overdue']).rjust(8)}                    │
  ├─────────────────────────────────────────────────────────┤
  │                   FINE SUMMARY                          │
  ├─────────────────────────────────────────────────────────┤
  │  Total Fines Raised    : ₹{f"{float(txn_stats['total_fines']):.2f}".rjust(9)}                   │
  │  Fines Collected       : ₹{f"{float(txn_stats['fines_collected']):.2f}".rjust(9)}                   │
  │  Pending Fine Balance  : ₹{f"{float(txn_stats['total_fines']) - float(txn_stats['fines_collected']):.2f}".rjust(9)}                   │
  └─────────────────────────────────────────────────────────┘
  Report generated: {date.today().strftime(DATE_FORMAT)}
""")

        # Category breakdown
        categories = self.db.fetch_all("""
            SELECT
                COALESCE(category, 'Uncategorised') AS category,
                COUNT(*) AS titles,
                SUM(total_copies) AS copies
            FROM books
            GROUP BY category
            ORDER BY copies DESC
        """)

        if categories:
            print("\n  Books by Category:\n")
            headers = ["Category", "Titles", "Copies"]
            data = [[c["category"], c["titles"], c["copies"]] for c in categories]
            print_table(headers, data, "")
