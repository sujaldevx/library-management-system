#!/usr/bin/env python3
"""
main.py
=======
Entry point for the Library Management System.

Usage:
    python main.py

Requirements:
    - Python 3.10+
    - mysql-connector-python  (pip install mysql-connector-python)
    - A running MySQL server with the schema loaded from database/schema.sql
    - DB credentials configured in config/settings.py
"""

import sys
import os

# Ensure the project root is on the path so all imports resolve correctly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.library import Library


def main():
    app = Library()
    app.run()


if __name__ == "__main__":
    main()
