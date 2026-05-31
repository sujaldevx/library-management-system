# ============================================================
# config/settings.py
# Central configuration for the Library Management System
# ============================================================

# --- Database Configuration ---
DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "root",
    "password": "QWASzx123!@#",   # <-- Change this
    "database": "library_db",
    "charset":  "utf8mb4",
    "autocommit": False,
}

# --- Application Settings ---
APP_NAME    = "Library Management System"
APP_VERSION = "1.0.0"
APP_AUTHOR  = "CS Internship Portfolio"

# --- Fine Settings (loaded from DB; these are fallback defaults) ---
DEFAULT_LOAN_DAYS  = 14       # Days before a book is overdue
DEFAULT_FINE_PER_DAY = 2.00  # Rupees per day
DEFAULT_MAX_FINE   = 200.00  # Maximum fine cap

# --- Display Settings ---
TABLE_WIDTH = 100             # Console table width in characters
DATE_FORMAT = "%Y-%m-%d"

# --- Security ---
HASH_ALGORITHM = "sha256"     # Used in SHA2() matching Python's hashlib
