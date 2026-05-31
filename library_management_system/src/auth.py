"""
src/auth.py
===========
Authentication module — handles login, logout, and session state.
Passwords are compared using SHA-256 hash matching MySQL's SHA2(..., 256).
"""

import hashlib
from src.database_manager import DatabaseManager
from src.utils import print_error, print_success, _BOLD, _CYAN, _RESET
from config.settings import APP_NAME, HASH_ALGORITHM


class Auth:
    """
    Manages user authentication and session state.

    Session dict keys:
        user_id   (int)  : Logged-in user's primary key
        username  (str)  : Login username
        role      (str)  : 'admin' or 'student'
        student_id(int)  : Set only when role == 'student'
        full_name (str)  : Student's full name (student role only)
    """

    def __init__(self, db: DatabaseManager):
        self.db      = db
        self.session: dict | None = None  # None means no one is logged in

    # ------------------------------------------------------------------
    # LOGIN
    # ------------------------------------------------------------------

    def login(self) -> bool:
        """
        Prompt for credentials and authenticate.
        Returns True on successful login.
        """
        print(f"\n{'─' * 50}")
        print(f"  {_BOLD}{_CYAN}Welcome to {APP_NAME}{_RESET}")
        print(f"{'─' * 50}")

        username = input("  Username : ").strip()
        password = input("  Password : ").strip()

        if not username or not password:
            print_error("Username and password cannot be empty.")
            return False

        # Hash password with SHA-256 to match DB storage
        pw_hash = hashlib.new(HASH_ALGORITHM, password.encode()).hexdigest()

        user = self.db.fetch_one(
            "SELECT * FROM users WHERE username=%s AND password=%s AND is_active=1",
            (username, pw_hash)
        )

        if not user:
            print_error("Invalid username or password.")
            return False

        # Build session
        self.session = {
            "user_id":  user["user_id"],
            "username": user["username"],
            "role":     user["role"],
        }

        # Augment session for students
        if user["role"] == "student":
            profile = self.db.fetch_one(
                "SELECT student_id, full_name FROM students WHERE user_id=%s",
                (user["user_id"],)
            )
            if profile:
                self.session["student_id"] = profile["student_id"]
                self.session["full_name"]  = profile["full_name"]

        role_label = "Administrator" if user["role"] == "admin" else "Student"
        print_success(f"Logged in as {role_label}: {username}")
        return True

    # ------------------------------------------------------------------
    # LOGOUT
    # ------------------------------------------------------------------

    def logout(self):
        """Clear the current session."""
        if self.session:
            print_success(f"Goodbye, {self.session['username']}! Logged out.")
        self.session = None

    # ------------------------------------------------------------------
    # SESSION HELPERS
    # ------------------------------------------------------------------

    def is_logged_in(self) -> bool:
        return self.session is not None

    def is_admin(self) -> bool:
        return self.session is not None and self.session.get("role") == "admin"

    def is_student(self) -> bool:
        return self.session is not None and self.session.get("role") == "student"

    def get_user_id(self) -> int | None:
        return self.session.get("user_id") if self.session else None

    def get_student_id(self) -> int | None:
        return self.session.get("student_id") if self.session else None
