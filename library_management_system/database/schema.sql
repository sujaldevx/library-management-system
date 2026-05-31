-- ============================================================
-- Library Management System - Database Schema
-- Author: CS Internship Portfolio Project
-- Description: Normalized MySQL schema for a Library Management System
-- ============================================================

CREATE DATABASE IF NOT EXISTS library_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE library_db;

-- ============================================================
-- TABLE: users
-- Stores admin and student login credentials
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    user_id     INT AUTO_INCREMENT PRIMARY KEY,
    username    VARCHAR(50)  NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,          -- SHA-256 hashed
    role        ENUM('admin', 'student') NOT NULL DEFAULT 'student',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active   TINYINT(1) DEFAULT 1
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: students
-- Stores student profile information
-- ============================================================
CREATE TABLE IF NOT EXISTS students (
    student_id      INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    full_name       VARCHAR(100) NOT NULL,
    email           VARCHAR(100) NOT NULL UNIQUE,
    phone           VARCHAR(15),
    department      VARCHAR(100),
    enrollment_year YEAR,
    max_books       INT DEFAULT 3,              -- max books allowed at a time
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: books
-- Stores book catalog information
-- ============================================================
CREATE TABLE IF NOT EXISTS books (
    book_id         INT AUTO_INCREMENT PRIMARY KEY,
    isbn            VARCHAR(20)  NOT NULL UNIQUE,
    title           VARCHAR(255) NOT NULL,
    author          VARCHAR(150) NOT NULL,
    publisher       VARCHAR(150),
    category        VARCHAR(100),
    edition         VARCHAR(20),
    publish_year    YEAR,
    total_copies    INT NOT NULL DEFAULT 1,
    available_copies INT NOT NULL DEFAULT 1,
    rack_number     VARCHAR(10),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_copies CHECK (available_copies >= 0 AND available_copies <= total_copies)
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: transactions
-- Tracks book issue and return events
-- ============================================================
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id  INT AUTO_INCREMENT PRIMARY KEY,
    student_id      INT NOT NULL,
    book_id         INT NOT NULL,
    issue_date      DATE NOT NULL,
    due_date        DATE NOT NULL,
    return_date     DATE DEFAULT NULL,           -- NULL = not yet returned
    fine_amount     DECIMAL(8, 2) DEFAULT 0.00,
    fine_paid       TINYINT(1) DEFAULT 0,
    status          ENUM('issued', 'returned', 'overdue') DEFAULT 'issued',
    issued_by       INT NOT NULL,               -- admin user_id who issued
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id)  REFERENCES students(student_id) ON DELETE RESTRICT,
    FOREIGN KEY (book_id)     REFERENCES books(book_id) ON DELETE RESTRICT,
    FOREIGN KEY (issued_by)   REFERENCES users(user_id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- ============================================================
-- TABLE: fine_config
-- Configurable fine rules
-- ============================================================
CREATE TABLE IF NOT EXISTS fine_config (
    config_id       INT AUTO_INCREMENT PRIMARY KEY,
    loan_period_days INT NOT NULL DEFAULT 14,
    fine_per_day    DECIMAL(5, 2) NOT NULL DEFAULT 2.00,
    max_fine        DECIMAL(8, 2) NOT NULL DEFAULT 200.00,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================
-- INDEXES for performance
-- ============================================================
CREATE INDEX idx_books_title    ON books(title);
CREATE INDEX idx_books_author   ON books(author);
CREATE INDEX idx_books_isbn     ON books(isbn);
CREATE INDEX idx_trans_student  ON transactions(student_id);
CREATE INDEX idx_trans_status   ON transactions(status);
CREATE INDEX idx_trans_due_date ON transactions(due_date);

-- ============================================================
-- SAMPLE DATA
-- ============================================================

-- Admin user (password: Admin@123)
INSERT INTO users (username, password, role) VALUES
('admin',    SHA2('Admin@123', 256),   'admin'),
('librarian',SHA2('Lib@2024',  256),   'admin');

-- Student users (password: Student@123)
INSERT INTO users (username, password, role) VALUES
('alice01',  SHA2('Student@123', 256), 'student'),
('bob02',    SHA2('Student@123', 256), 'student'),
('carol03',  SHA2('Student@123', 256), 'student'),
('david04',  SHA2('Student@123', 256), 'student'),
('eve05',    SHA2('Student@123', 256), 'student');

-- Student profiles
INSERT INTO students (user_id, full_name, email, phone, department, enrollment_year) VALUES
(3, 'Alice Sharma',   'alice@college.edu',  '9876543210', 'Computer Science', 2022),
(4, 'Bob Mehta',      'bob@college.edu',    '9876543211', 'Electronics',       2022),
(5, 'Carol Gupta',    'carol@college.edu',  '9876543212', 'Mechanical',        2023),
(6, 'David Singh',    'david@college.edu',  '9876543213', 'Computer Science',  2021),
(7, 'Eve Patel',      'eve@college.edu',    '9876543214', 'Information Tech',  2023);

-- Book catalog
INSERT INTO books (isbn, title, author, publisher, category, edition, publish_year, total_copies, available_copies, rack_number) VALUES
('978-0-13-468599-1', 'The C Programming Language',          'Kernighan & Ritchie',  'Prentice Hall',      'Programming',        '2nd', 1988, 3, 3, 'A-01'),
('978-0-20-135088-4', 'The Pragmatic Programmer',            'Hunt & Thomas',        'Addison-Wesley',     'Software Engineering','2nd', 2019, 2, 2, 'A-02'),
('978-0-13-110362-7', 'Introduction to Algorithms (CLRS)',   'Cormen et al.',        'MIT Press',          'Algorithms',         '4th', 2022, 4, 4, 'B-01'),
('978-0-13-235088-4', 'Clean Code',                          'Robert C. Martin',     'Prentice Hall',      'Software Engineering','1st', 2008, 2, 2, 'A-03'),
('978-0-13-110363-4', 'Design Patterns',                     'GoF',                  'Addison-Wesley',     'Software Design',    '1st', 1994, 3, 3, 'A-04'),
('978-1-49-195016-0', 'Python Crash Course',                 'Eric Matthes',         'No Starch Press',    'Programming',        '3rd', 2023, 5, 5, 'C-01'),
('978-0-13-468598-4', 'Operating System Concepts',           'Silberschatz et al.',  'Wiley',              'Operating Systems',  '10th',2018, 3, 3, 'D-01'),
('978-1-59-327584-6', 'Computer Networks',                   'Andrew S. Tanenbaum',  'Pearson',            'Networking',         '5th', 2010, 2, 2, 'D-02'),
('978-0-13-468600-4', 'Database System Concepts',            'Silberschatz et al.',  'McGraw-Hill',        'Databases',          '7th', 2019, 3, 3, 'E-01'),
('978-0-59-651798-1', 'JavaScript: The Good Parts',          'Douglas Crockford',    'O\'Reilly',          'Programming',        '1st', 2008, 2, 2, 'C-02'),
('978-0-13-110364-1', 'Artificial Intelligence: A Modern Approach','Russell & Norvig','Pearson',           'AI/ML',              '4th', 2020, 2, 2, 'F-01'),
('978-1-49-192142-9', 'Deep Learning',                       'Goodfellow et al.',    'MIT Press',          'AI/ML',              '1st', 2016, 1, 1, 'F-02'),
('978-0-13-468601-1', 'Computer Organization and Design',    'Patterson & Hennessy', 'Morgan Kaufmann',    'Computer Architecture','6th',2020, 2, 2, 'G-01'),
('978-0-20-161622-4', 'The Mythical Man-Month',              'Frederick P. Brooks',  'Addison-Wesley',     'Software Engineering','2nd', 1995, 1, 1, 'A-05'),
('978-1-49-194707-8', 'Fluent Python',                       'Luciano Ramalho',      'O\'Reilly',          'Programming',        '2nd', 2022, 2, 2, 'C-03');

-- Fine configuration
INSERT INTO fine_config (loan_period_days, fine_per_day, max_fine) VALUES (14, 2.00, 200.00);

-- Sample transactions (some active, some returned, some overdue)
INSERT INTO transactions (student_id, book_id, issue_date, due_date, return_date, fine_amount, fine_paid, status, issued_by) VALUES
(1, 1,  CURDATE() - INTERVAL 5 DAY,  CURDATE() + INTERVAL 9 DAY,  NULL,        0.00, 0, 'issued',   1),
(1, 6,  CURDATE() - INTERVAL 20 DAY, CURDATE() - INTERVAL 6 DAY,  NULL,        12.00,0, 'overdue',  1),
(2, 3,  CURDATE() - INTERVAL 10 DAY, CURDATE() + INTERVAL 4 DAY,  NULL,        0.00, 0, 'issued',   1),
(3, 7,  CURDATE() - INTERVAL 30 DAY, CURDATE() - INTERVAL 16 DAY, CURDATE() - INTERVAL 14 DAY, 0.00, 1, 'returned', 1),
(4, 2,  CURDATE() - INTERVAL 18 DAY, CURDATE() - INTERVAL 4 DAY,  NULL,        8.00, 0, 'overdue',  1),
(5, 5,  CURDATE() - INTERVAL 3 DAY,  CURDATE() + INTERVAL 11 DAY, NULL,        0.00, 0, 'issued',   1),
(2, 9,  CURDATE() - INTERVAL 15 DAY, CURDATE() - INTERVAL 1 DAY,  CURDATE(),   2.00, 0, 'returned', 1),
(3, 11, CURDATE() - INTERVAL 7 DAY,  CURDATE() + INTERVAL 7 DAY,  NULL,        0.00, 0, 'issued',   1);

-- Update available_copies to reflect active issues
UPDATE books SET available_copies = available_copies - 1 WHERE book_id IN (1, 3, 5, 11);
UPDATE books SET available_copies = available_copies - 1 WHERE book_id IN (6, 2);

-- ============================================================
-- VIEWS for reporting
-- ============================================================

CREATE OR REPLACE VIEW v_active_issues AS
    SELECT
        t.transaction_id,
        s.full_name      AS student_name,
        s.department,
        b.title          AS book_title,
        b.isbn,
        t.issue_date,
        t.due_date,
        DATEDIFF(CURDATE(), t.due_date) AS days_overdue,
        t.status
    FROM transactions t
    JOIN students s ON t.student_id = s.student_id
    JOIN books    b ON t.book_id    = b.book_id
    WHERE t.return_date IS NULL;

CREATE OR REPLACE VIEW v_overdue_books AS
    SELECT * FROM v_active_issues
    WHERE days_overdue > 0;

CREATE OR REPLACE VIEW v_most_borrowed AS
    SELECT
        b.book_id,
        b.title,
        b.author,
        b.category,
        COUNT(t.transaction_id) AS borrow_count
    FROM books b
    LEFT JOIN transactions t ON b.book_id = t.book_id
    GROUP BY b.book_id, b.title, b.author, b.category
    ORDER BY borrow_count DESC;
