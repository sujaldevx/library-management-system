"""
src/utils.py
============
Shared utility functions used across the application:
  - Console table rendering
  - Colored output helpers
  - Validated input prompts
  - Confirmation prompts
"""

import re
import os
from datetime import datetime
from config.settings import TABLE_WIDTH, DATE_FORMAT

# ANSI color codes (work on Linux/Mac; on Windows use colorama or disable)
_GREEN  = "\033[92m"
_RED    = "\033[91m"
_YELLOW = "\033[93m"
_CYAN   = "\033[96m"
_BOLD   = "\033[1m"
_RESET  = "\033[0m"


# ─────────────────────────────────────────────────────────────
# CONSOLE OUTPUT HELPERS
# ─────────────────────────────────────────────────────────────

def print_success(msg: str):
    print(f"\n  {_GREEN}✔  {msg}{_RESET}\n")

def print_error(msg: str):
    print(f"\n  {_RED}✘  {msg}{_RESET}\n")

def print_info(msg: str):
    print(f"\n  {_YELLOW}ℹ  {msg}{_RESET}\n")

def print_header(title: str):
    """Print a prominent section header."""
    print(f"\n{'═' * TABLE_WIDTH}")
    print(f"  {_BOLD}{_CYAN}{title}{_RESET}")
    print(f"{'═' * TABLE_WIDTH}")

def clear_screen():
    """Clear the terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")


# ─────────────────────────────────────────────────────────────
# TABLE PRINTER
# ─────────────────────────────────────────────────────────────

def print_table(headers: list, rows: list, title: str = ""):
    """
    Render a formatted text table to the console.

    Args:
        headers : Column header labels
        rows    : List of row lists (values will be str-converted)
        title   : Optional title printed above the table
    """
    if not rows:
        print_info("No data to display.")
        return

    # Convert all values to strings
    str_rows = [[str(cell) for cell in row] for row in rows]
    str_hdrs = [str(h) for h in headers]

    # Compute column widths
    col_widths = [len(h) for h in str_hdrs]
    for row in str_rows:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                col_widths[i] = max(col_widths[i], len(cell))

    sep   = "─" * (sum(col_widths) + len(col_widths) * 3 + 1)
    fmt   = "│ " + " │ ".join(f"{{:<{w}}}" for w in col_widths) + " │"
    h_fmt = "│ " + " │ ".join(f"{_BOLD}{{:<{w}}}{_RESET}" for w in col_widths) + " │"

    if title:
        print(f"\n  {_CYAN}{_BOLD}{title}{_RESET}")
    print(f"┌{sep}┐")
    print(h_fmt.format(*str_hdrs))
    print(f"├{sep}┤")
    for row in str_rows:
        # Pad row if it has fewer columns than headers
        padded = row + [""] * (len(headers) - len(row))
        print(fmt.format(*padded[:len(headers)]))
    print(f"└{sep}┘")


# ─────────────────────────────────────────────────────────────
# INPUT VALIDATION HELPERS
# ─────────────────────────────────────────────────────────────

def get_valid_input(
    prompt: str,
    min_len: int = 1,
    max_len: int = 255,
    optional: bool = False
) -> str:
    """
    Prompt until the user enters a string of acceptable length.
    If optional=True, an empty string is allowed.
    """
    while True:
        val = input(f"  {prompt}").strip()
        if optional and val == "":
            return ""
        if len(val) < min_len:
            print(f"  {_RED}→ Must be at least {min_len} character(s).{_RESET}")
        elif len(val) > max_len:
            print(f"  {_RED}→ Must be at most {max_len} character(s).{_RESET}")
        else:
            return val


def get_valid_int(prompt: str, min_val: int = 0, max_val: int = 10_000_000) -> int:
    """Prompt until the user enters a valid integer in [min_val, max_val]."""
    while True:
        raw = input(f"  {prompt}").strip()
        try:
            val = int(raw)
            if val < min_val:
                print(f"  {_RED}→ Value must be ≥ {min_val}.{_RESET}")
            elif val > max_val:
                print(f"  {_RED}→ Value must be ≤ {max_val}.{_RESET}")
            else:
                return val
        except ValueError:
            print(f"  {_RED}→ Please enter a valid integer.{_RESET}")


def get_valid_year(prompt: str, optional: bool = False) -> int | None:
    """Prompt until the user enters a valid 4-digit year."""
    current_year = datetime.now().year
    while True:
        raw = input(f"  {prompt}").strip()
        if optional and raw == "":
            return None
        try:
            year = int(raw)
            if 1800 <= year <= current_year:
                return year
            print(f"  {_RED}→ Enter a year between 1800 and {current_year}.{_RESET}")
        except ValueError:
            if optional:
                return None
            print(f"  {_RED}→ Please enter a 4-digit year.{_RESET}")


def get_valid_email(prompt: str) -> str:
    """Prompt until the user enters a syntactically valid email address."""
    pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    while True:
        val = input(f"  {prompt}").strip()
        if pattern.match(val):
            return val
        print(f"  {_RED}→ Invalid email format. Example: user@domain.com{_RESET}")


def get_valid_phone(prompt: str, optional: bool = False) -> str | None:
    """Prompt until the user enters a 10-digit phone number."""
    while True:
        val = input(f"  {prompt}").strip()
        if optional and val == "":
            return None
        if re.match(r"^\d{10}$", val):
            return val
        print(f"  {_RED}→ Phone must be exactly 10 digits.{_RESET}")


def confirm_action(message: str) -> bool:
    """Prompt for yes/no confirmation. Returns True if user confirms."""
    ans = input(f"\n  {_YELLOW}  {message} [y/N]: {_RESET}").strip().lower()
    return ans == "y"
