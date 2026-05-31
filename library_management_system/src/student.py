"""
src/student.py
==============
Student class - encapsulates all student management operations:
  add, delete, update, view, and record lookup.
"""

import hashlib
from src.database_manager import DatabaseManager
from src.utils import (
    print_table, print_success, print_error, print_info,
    get_valid_input, get_valid_email, get_valid_phone,
    get_valid_year, get_valid_int, confirm_action
)
from config.settings import HASH_ALGORITHM


class Student:
    """
    Handles all student profile CRUD operations and related queries.

    A student record has two parts:
      - users table     : username, hashed password, role
      - students table  : full profile linked via user_id FK
    """

    def __init__(self, db: DatabaseManager):
        self.db = db

    # ------------------------------------------------------------------
    # ADD STUDENT
    # ------------------------------------------------------------------

    def add_student(self):
        """Create a new student user account and profile."""
        print("\n" + "─" * 50)
        print("  ADD NEW STUDENT")
        print("─" * 50)

        full_name       = get_valid_input("Full Name        : ", min_len=3, max_len=100)
        username        = get_valid_input("Username         : ", min_len=4, max_len=50)
        email           = get_valid_email("Email            : ")
        phone           = get_valid_phone("Phone (optional) : ", optional=True)
        department      = get_valid_input("Department       : ", min_len=2, max_len=100, optional=True)
        enrollment_year = get_valid_year ("Enrollment Year  : ", optional=True)
        password        = get_valid_input("Password         : ", min_len=6, max_len=50)

        # Check uniqueness
        if self.db.fetch_one("SELECT user_id FROM users WHERE username=%s", (username,)):
            print_error(f"Username '{username}' is already taken.")
            return
        if self.db.fetch_one("SELECT student_id FROM students WHERE email=%s", (email,)):
            print_error(f"Email '{email}' is already registered.")
            return

        # Hash password using SHA-256 (matches MySQL's SHA2(..., 256))
        hashed_pw = hashlib.sha256(password.encode()).hexdigest()

        # Insert into users table
        if not self.db.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, 'student')",
            (username, hashed_pw)
        ):
            print_error("Failed to create user account.")
            return

        user_id = self.db.get_last_insert_id()

        # Insert into students table
        if self.db.execute(
            """INSERT INTO students
                   (user_id, full_name, email, phone, department, enrollment_year)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (user_id, full_name, email, phone or None,
             department or None, enrollment_year or None)
        ):
            sid = self.db.get_last_insert_id()
            print_success(f"Student '{full_name}' added. (Student ID: {sid})")
        else:
            # Roll back user if student insert failed
            self.db.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
            print_error("Failed to create student profile. Rolled back user account.")

    # ------------------------------------------------------------------
    # DELETE STUDENT
    # ------------------------------------------------------------------

    def delete_student(self):
        """Delete a student after checking for active book issues."""
        print("\n" + "─" * 50)
        print("  DELETE STUDENT")
        print("─" * 50)

        student_id = get_valid_int("Enter Student ID to delete: ", min_val=1)
        student = self._fetch_student(student_id)
        if not student:
            print_error(f"No student found with ID {student_id}.")
            return

        # Prevent deletion if books are still issued
        active = self.db.fetch_one(
            "SELECT COUNT(*) AS cnt FROM transactions WHERE student_id=%s AND return_date IS NULL",
            (student_id,)
        )
        if active and active["cnt"] > 0:
            print_error(
                f"Cannot delete '{student['full_name']}' — "
                f"{active['cnt']} book(s) still issued."
            )
            return

        print_info(f"Student to delete: [{student_id}] {student['full_name']} — {student['email']}")
        if not confirm_action("Permanently delete this student?"):
            print_info("Delete cancelled.")
            return

        # Deleting from users cascades to students (FK ON DELETE CASCADE)
        if self.db.execute("DELETE FROM users WHERE user_id = %s", (student["user_id"],)):
            print_success(f"Student '{student['full_name']}' deleted successfully.")
        else:
            print_error("Failed to delete student.")

    # ------------------------------------------------------------------
    # UPDATE STUDENT
    # ------------------------------------------------------------------

    def update_student(self):
        """Update student profile details (press ENTER to keep current)."""
        print("\n" + "─" * 50)
        print("  UPDATE STUDENT DETAILS")
        print("─" * 50)

        student_id = get_valid_int("Enter Student ID to update: ", min_val=1)
        student = self._fetch_student(student_id)
        if not student:
            print_error(f"No student found with ID {student_id}.")
            return

        print_info(f"Updating: {student['full_name']}  (press ENTER to keep current value)")

        def prompt(field, current):
            val = input(f"  {field} [{current or ''}]: ").strip()
            return val if val else (current or "")

        full_name  = prompt("Full Name",       student["full_name"])
        email      = prompt("Email",           student["email"])
        phone      = prompt("Phone",           student["phone"])
        department = prompt("Department",      student["department"])

        if self.db.execute(
            """UPDATE students
               SET full_name=%s, email=%s, phone=%s, department=%s
               WHERE student_id=%s""",
            (full_name, email, phone or None, department or None, student_id)
        ):
            print_success("Student details updated successfully.")
        else:
            print_error("Failed to update student.")

    # ------------------------------------------------------------------
    # VIEW ALL STUDENTS
    # ------------------------------------------------------------------

    def view_all_students(self):
        """Display all student records with active issue count."""
        students = self.db.fetch_all("""
            SELECT
                s.student_id, u.username, s.full_name, s.email,
                s.department, s.enrollment_year,
                COALESCE(i.issued, 0) AS books_issued
            FROM students s
            JOIN users u ON s.user_id = u.user_id
            LEFT JOIN (
                SELECT student_id, COUNT(*) AS issued
                FROM transactions
                WHERE return_date IS NULL
                GROUP BY student_id
            ) i ON s.student_id = i.student_id
            ORDER BY s.full_name
        """)

        if not students:
            print_info("No students registered yet.")
            return

        headers = ["ID", "Username", "Full Name", "Email", "Dept.", "Year", "Issued"]
        rows = [
            [s["student_id"], s["username"], s["full_name"][:25],
             s["email"][:28], (s["department"] or "-")[:18],
             s["enrollment_year"] or "-", s["books_issued"]]
            for s in students
        ]
        print_table(headers, rows, f"Student Records — {len(students)} student(s)")

    # ------------------------------------------------------------------
    # VIEW STUDENT RECORD (borrowing history)
    # ------------------------------------------------------------------

    def view_student_record(self):
        """Show a specific student's full borrowing history."""
        print("\n" + "─" * 50)
        print("  STUDENT BORROWING RECORD")
        print("─" * 50)

        student_id = get_valid_int("Enter Student ID: ", min_val=1)
        student = self._fetch_student(student_id)
        if not student:
            print_error(f"No student found with ID {student_id}.")
            return

        print(f"\n  Student : {student['full_name']}")
        print(f"  Email   : {student['email']}")
        print(f"  Dept    : {student['department'] or 'N/A'}")

        history = self.db.fetch_all("""
            SELECT
                t.transaction_id, b.title, b.isbn,
                t.issue_date, t.due_date, t.return_date,
                t.fine_amount, t.status
            FROM transactions t
            JOIN books b ON t.book_id = b.book_id
            WHERE t.student_id = %s
            ORDER BY t.issue_date DESC
        """, (student_id,))

        if not history:
            print_info("  No borrowing history found.")
            return

        headers = ["Txn ID", "Title", "ISBN", "Issued", "Due", "Returned", "Fine", "Status"]
        rows = [
            [h["transaction_id"], h["title"][:30], h["isbn"],
             h["issue_date"], h["due_date"],
             h["return_date"] or "—",
             f"₹{h['fine_amount']:.2f}", h["status"]]
            for h in history
        ]
        print_table(headers, rows, "Borrowing History")

    # ------------------------------------------------------------------
    # HELPER METHODS
    # ------------------------------------------------------------------

    def _fetch_student(self, student_id: int) -> dict | None:
        """Fetch a student record joined with users table."""
        return self.db.fetch_one("""
            SELECT s.*, u.username, u.user_id
            FROM students s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.student_id = %s
        """, (student_id,))

    def view_student_record_by_id(self, student_id: int):
        """Show borrowing history for a given student (used by student self-service portal)."""
        student = self._fetch_student(student_id)
        if not student:
            print_error("Student record not found.")
            return

        print(f"\n  Student : {student['full_name']}")
        print(f"  Email   : {student['email']}")
        print(f"  Dept    : {student['department'] or 'N/A'}")

        history = self.db.fetch_all("""
            SELECT
                t.transaction_id, b.title, b.isbn,
                t.issue_date, t.due_date, t.return_date,
                t.fine_amount, t.fine_paid, t.status
            FROM transactions t
            JOIN books b ON t.book_id = b.book_id
            WHERE t.student_id = %s
            ORDER BY t.issue_date DESC
        """, (student_id,))

        if not history:
            print_info("No borrowing history found.")
            return

        headers = ["Txn", "Title", "ISBN", "Issued", "Due", "Returned", "Fine (₹)", "Paid", "Status"]
        rows = [
            [h["transaction_id"], h["title"][:28], h["isbn"],
             h["issue_date"], h["due_date"],
             h["return_date"] or "—",
             f"{float(h['fine_amount']):.2f}",
             "Yes" if h["fine_paid"] else "No",
             h["status"]]
            for h in history
        ]
        print_table(headers=headers, rows=rows, title="My Borrowing History")

    def exists(self, student_id: int) -> bool:
        """Return True if a student with this ID exists."""
        row = self.db.fetch_one(
            "SELECT student_id FROM students WHERE student_id = %s", (student_id,)
        )
        return row is not None

    def get_active_issue_count(self, student_id: int) -> int:
        """Return how many books this student currently has issued."""
        row = self.db.fetch_one(
            "SELECT COUNT(*) AS cnt FROM transactions WHERE student_id=%s AND return_date IS NULL",
            (student_id,)
        )
        return row["cnt"] if row else 0

    def get_max_books(self, student_id: int) -> int:
        """Return the max books this student can borrow simultaneously."""
        row = self.db.fetch_one(
            "SELECT max_books FROM students WHERE student_id = %s", (student_id,)
        )
        return row["max_books"] if row else 3
