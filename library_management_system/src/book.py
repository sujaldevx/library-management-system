"""
src/book.py
===========
Book class - encapsulates all book-related database operations:
  add, delete, update, search, and display.
"""

from src.database_manager import DatabaseManager
from src.utils import (
    print_table, print_success, print_error,
    print_info, get_valid_input, get_valid_year,
    get_valid_int, confirm_action
)


class Book:
    """
    Represents a library book and handles all book CRUD operations.

    Attributes:
        book_id       (int)  : Unique identifier (from DB)
        isbn          (str)  : International Standard Book Number
        title         (str)  : Book title
        author        (str)  : Author name(s)
        publisher     (str)  : Publisher name
        category      (str)  : Genre / subject category
        edition       (str)  : Edition string (e.g. "3rd")
        publish_year  (int)  : Year of publication
        total_copies  (int)  : Total copies owned
        available_copies (int): Copies currently on shelf
        rack_number   (str)  : Physical shelf location
    """

    def __init__(self, db: DatabaseManager):
        self.db = db

    # ------------------------------------------------------------------
    # ADD BOOK
    # ------------------------------------------------------------------

    def add_book(self):
        """Prompt for details and insert a new book into the catalog."""
        print("\n" + "─" * 50)
        print("  ADD NEW BOOK")
        print("─" * 50)

        isbn          = get_valid_input("ISBN            : ", min_len=5, max_len=20)
        title         = get_valid_input("Title           : ", min_len=1, max_len=255)
        author        = get_valid_input("Author          : ", min_len=2, max_len=150)
        publisher     = get_valid_input("Publisher       : ", min_len=1, max_len=150, optional=True)
        category      = get_valid_input("Category        : ", min_len=2, max_len=100, optional=True)
        edition       = get_valid_input("Edition         : ", min_len=1, max_len=20,  optional=True)
        publish_year  = get_valid_year ("Publish Year    : ")
        total_copies  = get_valid_int  ("Total Copies    : ", min_val=1, max_val=100)
        rack_number   = get_valid_input("Rack Number     : ", min_len=1, max_len=10,  optional=True)

        # Check for duplicate ISBN
        existing = self.db.fetch_one("SELECT book_id FROM books WHERE isbn = %s", (isbn,))
        if existing:
            print_error(f"A book with ISBN '{isbn}' already exists.")
            return

        query = """
            INSERT INTO books
                (isbn, title, author, publisher, category, edition,
                 publish_year, total_copies, available_copies, rack_number)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            isbn, title, author, publisher or None, category or None,
            edition or None, publish_year or None,
            total_copies, total_copies, rack_number or None
        )

        if self.db.execute(query, params):
            book_id = self.db.get_last_insert_id()
            print_success(f"Book added successfully! (Book ID: {book_id})")
        else:
            print_error("Failed to add book. Please try again.")

    # ------------------------------------------------------------------
    # DELETE BOOK
    # ------------------------------------------------------------------

    def delete_book(self):
        """Delete a book by ID after checking it has no active issues."""
        print("\n" + "─" * 50)
        print("  DELETE BOOK")
        print("─" * 50)

        book_id = get_valid_int("Enter Book ID to delete: ", min_val=1)

        book = self.db.fetch_one("SELECT * FROM books WHERE book_id = %s", (book_id,))
        if not book:
            print_error(f"No book found with ID {book_id}.")
            return

        # Safety: don't delete if copies are currently issued
        issued = self.db.fetch_one(
            "SELECT COUNT(*) AS cnt FROM transactions WHERE book_id=%s AND return_date IS NULL",
            (book_id,)
        )
        if issued and issued["cnt"] > 0:
            print_error(
                f"Cannot delete '{book['title']}' – "
                f"{issued['cnt']} copy/copies currently issued."
            )
            return

        print_info(f"Book to delete: [{book_id}] {book['title']} by {book['author']}")
        if not confirm_action("Permanently delete this book?"):
            print_info("Delete cancelled.")
            return

        if self.db.execute("DELETE FROM books WHERE book_id = %s", (book_id,)):
            print_success(f"Book '{book['title']}' deleted successfully.")
        else:
            print_error("Failed to delete book.")

    # ------------------------------------------------------------------
    # UPDATE BOOK
    # ------------------------------------------------------------------

    def update_book(self):
        """Update book details (leave blank to keep current value)."""
        print("\n" + "─" * 50)
        print("  UPDATE BOOK DETAILS")
        print("─" * 50)

        book_id = get_valid_int("Enter Book ID to update: ", min_val=1)
        book = self.db.fetch_one("SELECT * FROM books WHERE book_id = %s", (book_id,))
        if not book:
            print_error(f"No book found with ID {book_id}.")
            return

        print_info(f"Updating: {book['title']}  (press ENTER to keep current value)")

        def prompt(field, current):
            val = input(f"  {field} [{current}]: ").strip()
            return val if val else current

        title        = prompt("Title",        book["title"])
        author       = prompt("Author",       book["author"])
        publisher    = prompt("Publisher",    book["publisher"] or "")
        category     = prompt("Category",     book["category"] or "")
        edition      = prompt("Edition",      book["edition"] or "")
        rack_number  = prompt("Rack Number",  book["rack_number"] or "")

        # Handle total_copies carefully — can't go below currently-issued
        issued_count = book["total_copies"] - book["available_copies"]
        try:
            raw = input(f"  Total Copies [{book['total_copies']}]: ").strip()
            total_copies = int(raw) if raw else book["total_copies"]
            if total_copies < issued_count:
                print_error(
                    f"Cannot set total copies below currently issued count ({issued_count})."
                )
                total_copies = book["total_copies"]
        except ValueError:
            total_copies = book["total_copies"]

        available = total_copies - issued_count

        query = """
            UPDATE books
            SET title=%s, author=%s, publisher=%s, category=%s,
                edition=%s, rack_number=%s,
                total_copies=%s, available_copies=%s
            WHERE book_id = %s
        """
        params = (
            title, author, publisher or None, category or None,
            edition or None, rack_number or None,
            total_copies, available, book_id
        )

        if self.db.execute(query, params):
            print_success("Book details updated successfully.")
        else:
            print_error("Failed to update book.")

    # ------------------------------------------------------------------
    # SEARCH BOOK
    # ------------------------------------------------------------------

    def search_book(self):
        """Search books by title, author, ISBN, or category."""
        print("\n" + "─" * 50)
        print("  SEARCH BOOKS")
        print("─" * 50)
        print("  1. Search by Title")
        print("  2. Search by Author")
        print("  3. Search by ISBN")
        print("  4. Search by Category")

        choice = input("\n  Select search type [1-4]: ").strip()
        field_map = {
            "1": ("title",    "Title"),
            "2": ("author",   "Author"),
            "3": ("isbn",     "ISBN"),
            "4": ("category", "Category"),
        }

        if choice not in field_map:
            print_error("Invalid choice.")
            return

        field, label = field_map[choice]
        keyword = input(f"  Enter {label}: ").strip()
        if not keyword:
            print_error("Search keyword cannot be empty.")
            return

        query = f"""
            SELECT book_id, isbn, title, author, category,
                   edition, total_copies, available_copies, rack_number
            FROM books
            WHERE {field} LIKE %s
            ORDER BY title
        """
        books = self.db.fetch_all(query, (f"%{keyword}%",))

        if not books:
            print_info(f"No books found matching '{keyword}'.")
            return

        headers = ["ID", "ISBN", "Title", "Author", "Category",
                   "Edition", "Total", "Available", "Rack"]
        rows = [
            [b["book_id"], b["isbn"], b["title"][:35], b["author"][:25],
             b["category"] or "-", b["edition"] or "-",
             b["total_copies"], b["available_copies"], b["rack_number"] or "-"]
            for b in books
        ]
        print_table(headers, rows, f"Search Results: {len(books)} book(s) found")

    # ------------------------------------------------------------------
    # DISPLAY ALL BOOKS
    # ------------------------------------------------------------------

    def display_all_books(self):
        """Display the full book catalog with availability status."""
        books = self.db.fetch_all("""
            SELECT book_id, isbn, title, author, category,
                   total_copies, available_copies, rack_number
            FROM books
            ORDER BY category, title
        """)

        if not books:
            print_info("No books in the catalog yet.")
            return

        headers = ["ID", "ISBN", "Title", "Author", "Category",
                   "Total", "Avail.", "Rack"]
        rows = [
            [b["book_id"], b["isbn"], b["title"][:38], b["author"][:22],
             (b["category"] or "-")[:15],
             b["total_copies"], b["available_copies"], b["rack_number"] or "-"]
            for b in books
        ]
        print_table(headers, rows, f"Book Catalog — {len(books)} title(s)")

    # ------------------------------------------------------------------
    # HELPER: check availability
    # ------------------------------------------------------------------

    def is_available(self, book_id: int) -> bool:
        """Return True if at least one copy is available for issue."""
        row = self.db.fetch_one(
            "SELECT available_copies FROM books WHERE book_id = %s", (book_id,)
        )
        return bool(row and row["available_copies"] > 0)
