"""
src/library.py
==============
Library class — the central orchestrator of the application.
Owns the main menu loop and delegates to specialised modules:
  Auth, Book, Student, Transaction, Reports.
"""

from src.database_manager import DatabaseManager
from src.auth        import Auth
from src.book        import Book
from src.student     import Student
from src.transaction import Transaction
from src.reports     import Reports
from src.utils       import clear_screen, print_error, print_info
from src.utils       import _BOLD, _CYAN, _YELLOW, _GREEN, _RED, _RESET
from config.settings import APP_NAME, APP_VERSION


class Library:
    """
    Top-level application class.
    Wires together all subsystems and runs the main event loop.
    """

    def __init__(self):
        self.db          = DatabaseManager()
        self.auth        = Auth(self.db)
        self.book_mgr    = Book(self.db)
        self.student_mgr = Student(self.db)
        self.txn_mgr     = Transaction(self.db)
        self.report_mgr  = Reports(self.db)

    # ------------------------------------------------------------------
    # Application Entry Point
    # ------------------------------------------------------------------

    def run(self):
        """Connect to DB, then enter the main loop."""
        if not self.db.connect():
            self.txn_mgr._load_fine_config()
            return

        # Update overdue statuses on startup
        self.txn_mgr.update_overdue_status()

        self._print_banner()

        while True:
            try:
                if not self.auth.is_logged_in():
                    if not self._login_screen():
                        break
                elif self.auth.is_admin():
                    self._admin_menu()
                else:
                    self._student_menu()
            except KeyboardInterrupt:
                print("\n")
                print_info("Use option 0 to logout or exit.")
            except Exception as e:
                print_error(f"Unexpected error: {e}")

        self.db.disconnect()
        print(f"\n  {_CYAN}Thank you for using {APP_NAME}. Goodbye!{_RESET}\n")

    # ------------------------------------------------------------------
    # Login Screen
    # ------------------------------------------------------------------

    def _login_screen(self) -> bool:
        """Show login prompt. Returns False if user wants to exit."""
        print(f"\n  {_YELLOW}[0] Exit  [Any key] Login{_RESET}")
        choice = input("  → ").strip()
        if choice == "0":
            return False
        return self.auth.login()

    # ------------------------------------------------------------------
    # ADMIN MENU
    # ------------------------------------------------------------------

    def _admin_menu(self):
        """Display and handle the administrator menu."""
        self._print_section_header("ADMINISTRATOR MENU")
        print(f"""
  {_BOLD}── Book Management ──────────────────────{_RESET}
  [1]  Add Book
  [2]  Delete Book
  [3]  Update Book Details
  [4]  Search Book
  [5]  View All Books

  {_BOLD}── Student Management ───────────────────{_RESET}
  [6]  Add Student
  [7]  Delete Student
  [8]  Update Student Details
  [9]  View All Students
  [10] View Student Record

  {_BOLD}── Issue / Return ───────────────────────{_RESET}
  [11] Issue Book
  [12] Return Book
  [13] View Issued Books

  {_BOLD}── Reports ──────────────────────────────{_RESET}
  [14] Overdue Books Report
  [15] Most Borrowed Books
  [16] Inventory Statistics

  {_BOLD}── System ───────────────────────────────{_RESET}
  [0]  Logout
""")
        choice = input("  Select option: ").strip()

        dispatch = {
            "1":  self.book_mgr.add_book,
            "2":  self.book_mgr.delete_book,
            "3":  self.book_mgr.update_book,
            "4":  self.book_mgr.search_book,
            "5":  self.book_mgr.display_all_books,
            "6":  self.student_mgr.add_student,
            "7":  self.student_mgr.delete_student,
            "8":  self.student_mgr.update_student,
            "9":  self.student_mgr.view_all_students,
            "10": self.student_mgr.view_student_record,
            "11": lambda: self.txn_mgr.issue_book(self.auth.get_user_id()),
            "12": self.txn_mgr.return_book,
            "13": self.txn_mgr.view_issued_books,
            "14": self.report_mgr.report_overdue_books,
            "15": self.report_mgr.report_most_borrowed,
            "16": self.report_mgr.report_inventory_stats,
            "0":  self.auth.logout,
        }

        if choice in dispatch:
            dispatch[choice]()
        else:
            print_error("Invalid option. Please enter a number from the menu.")

    # ------------------------------------------------------------------
    # STUDENT MENU
    # ------------------------------------------------------------------

    def _student_menu(self):
        """Display and handle the student self-service menu."""
        name = self.auth.session.get("full_name", self.auth.session["username"])
        self._print_section_header(f"STUDENT PORTAL — {name}")
        print(f"""
  [1]  Search Books
  [2]  View All Books
  [3]  My Borrowing History
  [0]  Logout
""")
        choice = input("  Select option: ").strip()

        if choice == "1":
            self.book_mgr.search_book()
        elif choice == "2":
            self.book_mgr.display_all_books()
        elif choice == "3":
            sid = self.auth.get_student_id()
            if sid:
                self.student_mgr.view_student_record_by_id(sid)
            else:
                print_error("Could not retrieve student profile.")
        elif choice == "0":
            self.auth.logout()
        else:
            print_error("Invalid option.")

    # ------------------------------------------------------------------
    # UI Helpers
    # ------------------------------------------------------------------

    def _print_banner(self):
        print(f"""
{'═' * 60}
  {_BOLD}{_CYAN}  {APP_NAME}  {_RESET}
  Version {APP_VERSION}
{'═' * 60}
""")

    def _print_section_header(self, title: str):
        print(f"\n{'─' * 60}")
        print(f"  {_BOLD}{title}{_RESET}")
        print(f"{'─' * 60}")
