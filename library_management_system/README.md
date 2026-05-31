# 📚 Library Management System

> A full-featured command-line Library Management System built with **Python 3** and **MySQL** — developed as an internship portfolio project demonstrating OOP, relational database design, and CLI application architecture.

---

## 🗂️ Table of Contents

- [Project Overview](#-project-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Architecture](#-project-architecture)
- [Database Schema](#-database-schema)
- [Installation & Setup](#-installation--setup)
- [Usage Guide](#-usage-guide)
- [Default Credentials](#-default-credentials)
- [Screenshots](#-screenshots)
- [Future Improvements](#-future-improvements)
- [Author](#-author)

---

## 📌 Project Overview

This Library Management System (LMS) enables a college library to manage its entire workflow through a command-line interface:

- **Admins** can manage the book catalog, student records, issue and return books, and generate analytical reports.
- **Students** can search the catalog and view their own borrowing history.

The system is architected following OOP principles with clearly separated modules, full input validation, and robust exception handling — making it a production-quality demonstration project.

---

## ✨ Features

### 🔐 User Authentication
| Feature | Description |
|---|---|
| Admin Login | Full access to all management features |
| Student Login | Read-only catalog access + personal history |
| Password Security | SHA-256 hashed passwords (matching MySQL SHA2) |
| Session Management | Role-based menu routing |

### 📖 Book Management
| Feature | Description |
|---|---|
| Add Book | ISBN, title, author, publisher, category, copies, rack |
| Delete Book | Safety check prevents deletion of issued books |
| Update Book | In-place field editing with current-value display |
| Search Book | By title, author, ISBN, or category (partial match) |
| View All Books | Sorted catalog with availability status |

### 🔄 Issue & Return System
| Feature | Description |
|---|---|
| Issue Book | Validates student limits, unpaid fines, availability |
| Return Book | Calculates overdue fine, marks copy as available |
| Due Date Tracking | 14-day loan period (configurable) |
| Fine Calculation | ₹2/day overdue, capped at ₹200 (configurable) |
| Fine Collection | Mark fine as paid during return flow |

### 👥 Student Management
| Feature | Description |
|---|---|
| Add Student | Creates user account + student profile atomically |
| Delete Student | Prevents deletion if books are active |
| Update Student | Edit profile fields |
| View All Students | Table with active issue counts |
| Student Record | Full borrowing history with fine status |

### 📊 Reports
| Report | Description |
|---|---|
| Currently Issued | All active issues with days-since-due |
| Overdue Books | Late returns with estimated fines |
| Most Borrowed | Ranked by transaction count |
| Inventory Stats | Titles, copies, fines, category breakdown |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.10+ |
| Database | MySQL 8.0+ |
| DB Connector | mysql-connector-python 8.3 |
| Architecture | Object-Oriented Programming |
| Interface | Command Line Interface (CLI) |

---

## 🏗️ Project Architecture

```
library_management_system/
│
├── main.py                  # Entry point — creates Library and calls run()
│
├── requirements.txt         # pip dependencies
│
├── config/
│   ├── __init__.py
│   └── settings.py          # DB config, fine rules, display constants
│
├── database/
│   └── schema.sql           # Full MySQL schema + sample data
│
└── src/
    ├── __init__.py
    ├── database_manager.py  # DatabaseManager — connection, execute, fetch
    ├── auth.py              # Auth — login, logout, session state
    ├── book.py              # Book — catalog CRUD operations
    ├── student.py           # Student — profile CRUD + history
    ├── transaction.py       # Transaction — issue, return, fine logic
    ├── reports.py           # Reports — analytics queries
    ├── library.py           # Library — main orchestrator + menus
    └── utils.py             # Shared helpers: table printer, validators
```

### Class Responsibilities

```
Library           ← Main orchestrator; owns all modules; runs menu loop
  ├── Auth          ← Authenticates users; holds session dict
  ├── Book          ← CRUD for books table
  ├── Student       ← CRUD for students + users tables
  ├── Transaction   ← Issue/return workflow + fine calculation
  ├── Reports       ← Read-only analytics
  └── DatabaseManager ← MySQL connector; execute/fetch methods
```

### Data Flow Example — Issue a Book

```
[Admin selects "Issue Book"]
        │
        ▼
Library._admin_menu() → Transaction.issue_book(admin_id)
        │
        ├─ Validates: Student exists? (DB query)
        ├─ Validates: Under borrow limit? (DB query)
        ├─ Validates: No unpaid fines? (DB query)
        ├─ Validates: Book available? (DB query)
        ├─ Validates: Not already issued to student? (DB query)
        │
        ├─ INSERT INTO transactions (...)
        └─ UPDATE books SET available_copies = available_copies - 1
```

---

## 🗄️ Database Schema

### Entity-Relationship Overview

```
users (1) ──────< students (1) ──────< transactions >────── (1) books
                                            │
                                            └── fine_config (1 row of rules)
```

### Tables

#### `users`
| Column | Type | Notes |
|---|---|---|
| user_id | INT PK | Auto-increment |
| username | VARCHAR(50) UNIQUE | Login name |
| password | VARCHAR(255) | SHA-256 hash |
| role | ENUM('admin','student') | Access level |
| is_active | TINYINT(1) | Soft disable support |

#### `students`
| Column | Type | Notes |
|---|---|---|
| student_id | INT PK | Auto-increment |
| user_id | INT FK → users | On delete cascade |
| full_name | VARCHAR(100) | |
| email | VARCHAR(100) UNIQUE | |
| phone | VARCHAR(15) | |
| department | VARCHAR(100) | |
| max_books | INT DEFAULT 3 | Per-student override |

#### `books`
| Column | Type | Notes |
|---|---|---|
| book_id | INT PK | Auto-increment |
| isbn | VARCHAR(20) UNIQUE | |
| title | VARCHAR(255) | Indexed |
| author | VARCHAR(150) | Indexed |
| total_copies | INT | Owned copies |
| available_copies | INT | Currently on shelf |
| rack_number | VARCHAR(10) | Physical location |

#### `transactions`
| Column | Type | Notes |
|---|---|---|
| transaction_id | INT PK | Auto-increment |
| student_id | INT FK → students | |
| book_id | INT FK → books | |
| issue_date | DATE | |
| due_date | DATE | issue + 14 days |
| return_date | DATE NULL | NULL = not returned |
| fine_amount | DECIMAL(8,2) | Calculated on return |
| fine_paid | TINYINT(1) | |
| status | ENUM('issued','returned','overdue') | |
| issued_by | INT FK → users | Issuing admin |

#### `fine_config`
Single-row configuration table for loan period, daily fine rate, and max fine cap.

### Views
| View | Purpose |
|---|---|
| `v_active_issues` | All currently issued books with overdue days |
| `v_overdue_books` | Subset of active issues past due date |
| `v_most_borrowed` | Books ranked by borrow count |

---

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.10 or higher
- MySQL Server 8.0 or higher
- pip (Python package manager)

### Step 1 — Clone the Repository

```bash
git clone https://github.com/your-username/library-management-system.git
cd library-management-system
```

### Step 2 — Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Set Up the MySQL Database

Log in to MySQL and run the schema script:

```bash
mysql -u root -p < database/schema.sql
```

Or paste the contents of `database/schema.sql` directly into MySQL Workbench / phpMyAdmin.

### Step 4 — Configure Database Credentials

Open `config/settings.py` and update the `DB_CONFIG` block:

```python
DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "root",
    "password": "YOUR_MYSQL_PASSWORD",  # ← Change this
    "database": "library_db",
    ...
}
```

### Step 5 — Run the Application

```bash
python main.py
```

---

## 🔑 Usage Guide

### Admin Workflow

1. Run `python main.py`
2. Enter admin credentials (see below)
3. Use the numbered menu to navigate:
   - **[1–5]** Manage books
   - **[6–10]** Manage students
   - **[11–13]** Issue and return books
   - **[14–16]** View reports
   - **[0]** Logout

### Student Workflow

1. Run `python main.py`
2. Enter student credentials
3. Search the catalog or view your borrowing history
4. Contact the library admin to issue/return books

---

## 🔑 Default Credentials

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@123` |
| Admin | `librarian` | `Lib@2024` |
| Student | `alice01` | `Student@123` |
| Student | `bob02` | `Student@123` |
| Student | `carol03` | `Student@123` |

> ⚠️ **Change all passwords before deploying to a production environment.**

---

## 📸 Screenshots

> _Run the application and capture screenshots for your portfolio._

| Screenshot | Description |
|---|---|
| `screenshots/01_login.png` | Login screen |
| `screenshots/02_admin_menu.png` | Admin main menu |
| `screenshots/03_add_book.png` | Add book form |
| `screenshots/04_issue_book.png` | Issue book workflow |
| `screenshots/05_return_book.png` | Return with fine calculation |
| `screenshots/06_overdue_report.png` | Overdue books report |
| `screenshots/07_inventory_stats.png` | Inventory statistics |
| `screenshots/08_student_portal.png` | Student self-service portal |

---

## 🚀 Future Improvements

### Short-term
- [ ] **Reservation system** — Students can reserve books that are currently issued
- [ ] **Email notifications** — Send due-date reminders via SMTP
- [ ] **Barcode scanning** — Input ISBN via barcode reader
- [ ] **Export to CSV/PDF** — Download reports as files

### Medium-term
- [ ] **Web interface** — Migrate CLI to a Flask/Django web app
- [ ] **REST API** — JSON API layer for mobile app integration
- [ ] **Admin dashboard** — Charts and graphs using matplotlib
- [ ] **Role-based permissions** — Granular permission levels

### Long-term
- [ ] **RFID integration** — Automate issue/return with RFID tags
- [ ] **Machine learning** — Book recommendation engine
- [ ] **Multi-branch support** — Manage multiple library branches
- [ ] **Digital lending** — Track e-book and digital resource loans

---

## 🧠 Key Learning Outcomes

This project demonstrates proficiency in:

- **OOP in Python** — Encapsulation, modular class design, single responsibility principle
- **Relational Database Design** — Normalization, foreign keys, constraints, indexes, views
- **SQL** — Complex JOINs, aggregation, subqueries, ENUM types, computed columns
- **Security basics** — Password hashing, role-based access control
- **Error handling** — Try/except, graceful degradation, user-friendly error messages
- **Input validation** — Regex, range checks, type coercion
- **CLI UX** — Formatted tables, color output, confirmation prompts

---

## 👤 Author

**Your Name**
Computer Science Student | Internship Portfolio Project

- GitHub: [@your-username](https://github.com/your-username)
- LinkedIn: [your-linkedin](https://linkedin.com/in/your-profile)
- Email: your.email@example.com

---

## 📄 License

This project is released under the [MIT License](LICENSE).

---

_Built with ❤️ as a Computer Science internship portfolio project._
