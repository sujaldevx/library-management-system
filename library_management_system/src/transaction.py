"""
src/transaction.py
==================
Transaction class — handles all book issue/return workflows,
due-date tracking, and fine calculation.
"""

from datetime import date, timedelta
from src.database_manager import DatabaseManager
from src.utils import (
    print_table, print_success, print_error, print_info,
    get_valid_int, confirm_action
)
from config.settings import (
    DEFAULT_LOAN_DAYS, DEFAULT_FINE_PER_DAY, DEFAULT_MAX_FINE, DATE_FORMAT
)


class Transaction:
    """
    Manages book issue and return transactions.

    Fine rules (loaded from DB at runtime):
      - Books are due after `loan_period_days` days
      - Overdue: ₹`fine_per_day` per day, capped at `max_fine`
    """

    def __init__(self, db: DatabaseManager):
        self.db = db
        self.loan_days = DEFAULT_LOAN_DAYS
        self.fine_per_day = DEFAULT_FINE_PER_DAY
        self.max_fine = DEFAULT_MAX_FINE
    # ------------------------------------------------------------------
    # Fine Configuration
    # ------------------------------------------------------------------

    def _load_fine_config(self):
        """Load fine rules from DB; fall back to config defaults."""
        config = self.db.fetch_one("SELECT * FROM fine_config LIMIT 1")
        if config:
            self.loan_days    = config["loan_period_days"]
            self.fine_per_day = float(config["fine_per_day"])
            self.max_fine     = float(config["max_fine"])
        else:
            self.loan_days    = DEFAULT_LOAN_DAYS
            self.fine_per_day = DEFAULT_FINE_PER_DAY
            self.max_fine     = DEFAULT_MAX_FINE

    # ------------------------------------------------------------------
    # ISSUE BOOK
    # ------------------------------------------------------------------

    def issue_book(self, admin_user_id: int):
        """
        Issue a book to a student.
        Checks:
          - Student exists
          - Student has not exceeded their book limit
          - Student has no unpaid fines
          - Book exists and has available copies
          - Book not already issued to this student
        """
        print("\n" + "─" * 50)
        print("  ISSUE BOOK")
        print("─" * 50)

        student_id = get_valid_int("Student ID  : ", min_val=1)
        book_id    = get_valid_int("Book ID     : ", min_val=1)

        # --- Validate student ---
        student = self.db.fetch_one(
            "SELECT s.*, u.username FROM students s JOIN users u ON s.user_id=u.user_id "
            "WHERE s.student_id=%s",
            (student_id,)
        )
        if not student:
            print_error(f"Student ID {student_id} not found.")
            return

        # Check borrow limit
        active_issues = self.db.fetch_one(
            "SELECT COUNT(*) AS cnt FROM transactions WHERE student_id=%s AND return_date IS NULL",
            (student_id,)
        )["cnt"]
        if active_issues >= student["max_books"]:
            print_error(
                f"{student['full_name']} already has {active_issues} book(s) issued. "
                f"Maximum allowed: {student['max_books']}."
            )
            return

        # Check unpaid fines
        unpaid = self.db.fetch_one(
            "SELECT SUM(fine_amount) AS total FROM transactions "
            "WHERE student_id=%s AND fine_paid=0 AND fine_amount>0",
            (student_id,)
        )
        if unpaid and unpaid["total"] and float(unpaid["total"]) > 0:
            print_error(
                f"{student['full_name']} has an unpaid fine of "
                f"₹{float(unpaid['total']):.2f}. Please clear dues first."
            )
            return

        # --- Validate book ---
        book = self.db.fetch_one(
            "SELECT * FROM books WHERE book_id=%s", (book_id,)
        )
        if not book:
            print_error(f"Book ID {book_id} not found.")
            return

        if book["available_copies"] < 1:
            print_error(f"'{book['title']}' has no available copies.")
            return

        # Prevent duplicate issue of same book to same student
        dup = self.db.fetch_one(
            "SELECT transaction_id FROM transactions "
            "WHERE student_id=%s AND book_id=%s AND return_date IS NULL",
            (student_id, book_id)
        )
        if dup:
            print_error("This book is already issued to this student.")
            return

        # --- Confirm & Issue ---
        issue_date = date.today()
        due_date   = issue_date + timedelta(days=self.loan_days)

        print(f"\n  Student : {student['full_name']} ({student['username']})")
        print(f"  Book    : {book['title']}")
        print(f"  Issue   : {issue_date.strftime(DATE_FORMAT)}")
        print(f"  Due     : {due_date.strftime(DATE_FORMAT)}  ({self.loan_days} days)")

        if not confirm_action("Confirm issue?"):
            print_info("Issue cancelled.")
            return

        # Insert transaction
        txn_ok = self.db.execute(
            """INSERT INTO transactions
                   (student_id, book_id, issue_date, due_date, status, issued_by)
               VALUES (%s, %s, %s, %s, 'issued', %s)""",
            (student_id, book_id, issue_date, due_date, admin_user_id)
        )
        if not txn_ok:
            print_error("Failed to create transaction record.")
            return

        # Decrement available_copies
        self.db.execute(
            "UPDATE books SET available_copies = available_copies - 1 WHERE book_id=%s",
            (book_id,)
        )
        txn_id = self.db.get_last_insert_id()
        print_success(
            f"Book issued! Transaction ID: {txn_id}. "
            f"Due: {due_date.strftime(DATE_FORMAT)}"
        )

    # ------------------------------------------------------------------
    # RETURN BOOK
    # ------------------------------------------------------------------

    def return_book(self):
        """
        Process a book return.
        Calculates fine if overdue and marks transaction as returned.
        """
        print("\n" + "─" * 50)
        print("  RETURN BOOK")
        print("─" * 50)

        txn_id = get_valid_int("Transaction ID : ", min_val=1)

        txn = self.db.fetch_one("""
            SELECT t.*, s.full_name, b.title
            FROM transactions t
            JOIN students s ON t.student_id = s.student_id
            JOIN books    b ON t.book_id    = b.book_id
            WHERE t.transaction_id = %s
        """, (txn_id,))

        if not txn:
            print_error(f"Transaction ID {txn_id} not found.")
            return

        if txn["return_date"] is not None:
            print_error(
                f"This book was already returned on {txn['return_date']}."
            )
            return

        return_date = date.today()
        fine = self._calculate_fine(txn["due_date"], return_date)

        print(f"\n  Student    : {txn['full_name']}")
        print(f"  Book       : {txn['title']}")
        print(f"  Issued On  : {txn['issue_date']}")
        print(f"  Due Date   : {txn['due_date']}")
        print(f"  Return Date: {return_date.strftime(DATE_FORMAT)}")

        if fine > 0:
            days_late = (return_date - txn["due_date"]).days
            print(f"\n  ⚠  Overdue by {days_late} day(s)")
            print(f"  Fine       : ₹{fine:.2f}")
        else:
            print(f"  Fine       : ₹0.00  (returned on time)")

        if not confirm_action("Confirm return?"):
            print_info("Return cancelled.")
            return

        status = "returned"
        ok = self.db.execute(
            """UPDATE transactions
               SET return_date=%s, fine_amount=%s, status=%s
               WHERE transaction_id=%s""",
            (return_date, fine, status, txn_id)
        )
        if not ok:
            print_error("Failed to update transaction record.")
            return

        # Increment available copies
        self.db.execute(
            "UPDATE books SET available_copies = available_copies + 1 WHERE book_id=%s",
            (txn["book_id"],)
        )

        if fine > 0:
            pay = input("  Collect fine now? [y/N]: ").strip().lower()
            if pay == "y":
                self.db.execute(
                    "UPDATE transactions SET fine_paid=1 WHERE transaction_id=%s",
                    (txn_id,)
                )
                print_success(f"Return processed. Fine of ₹{fine:.2f} collected.")
            else:
                print_success(
                    f"Return processed. Fine of ₹{fine:.2f} is pending payment."
                )
        else:
            print_success("Book returned successfully. No fine due.")

    # ------------------------------------------------------------------
    # FINE CALCULATION
    # ------------------------------------------------------------------

    def _calculate_fine(self, due_date: date, return_date: date) -> float:
        """
        Calculate overdue fine.
        Fine = days_overdue × fine_per_day, capped at max_fine.
        Returns 0.0 if returned on time.
        """
        if return_date <= due_date:
            return 0.0
        days_late = (return_date - due_date).days
        fine = days_late * self.fine_per_day
        return round(min(fine, self.max_fine), 2)

    # ------------------------------------------------------------------
    # UPDATE OVERDUE STATUS (batch job)
    # ------------------------------------------------------------------

    def update_overdue_status(self):
        """Mark all past-due unreturned transactions as 'overdue'."""
        updated = self.db.execute(
            """UPDATE transactions
               SET status='overdue'
               WHERE return_date IS NULL
                 AND due_date < CURDATE()
                 AND status='issued'"""
        )
        if updated:
            count = self.db.get_row_count()
            if count:
                print_info(f"Marked {count} transaction(s) as overdue.")

    # ------------------------------------------------------------------
    # VIEW CURRENTLY ISSUED BOOKS
    # ------------------------------------------------------------------

    def view_issued_books(self):
        """Display all books currently issued (not yet returned)."""
        rows = self.db.fetch_all("SELECT * FROM v_active_issues ORDER BY due_date")
        if not rows:
            print_info("No books currently issued.")
            return

        headers = ["Txn", "Student", "Dept", "Book Title", "Issued", "Due", "Days Late", "Status"]
        data = [
            [r["transaction_id"], r["student_name"][:20], (r["department"] or "-")[:12],
             r["book_title"][:30], r["issue_date"], r["due_date"],
             max(r["days_overdue"], 0), r["status"]]
            for r in rows
        ]
        print_table(headers, data, f"Currently Issued Books — {len(rows)} record(s)")
