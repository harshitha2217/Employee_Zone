from __future__ import annotations

import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("EMPLOYEE_DB", str(BASE_DIR / "employee_management.db"))).expanduser()
if not DB_PATH.is_absolute():
    DB_PATH = (BASE_DIR / DB_PATH).resolve()

def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn

def _employees_has_global_unique_employee_id(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='employees'").fetchone()
    if not row or not row[0]:
        return False
    sql = row[0].upper()
    return "EMPLOYEE_ID TEXT NOT NULL UNIQUE" in " ".join(sql.split())

def create_tables() -> None:
    conn = get_connection()
    try:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT NOT NULL,
                full_name TEXT NOT NULL,
                department TEXT NOT NULL,
                designation TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                join_date TEXT,
                salary REAL,
                status TEXT NOT NULL DEFAULT 'Active',
                address TEXT,
                UNIQUE(employee_id, department)
            )
            """
        )

        if _employees_has_global_unique_employee_id(conn):
            cols = [r[1] for r in conn.execute("PRAGMA table_info(employees)").fetchall()]
            if "id" in cols:
                conn.execute("BEGIN")
                conn.execute("DROP TABLE IF EXISTS employees_new")
                conn.execute(
                    """
                    CREATE TABLE employees_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        employee_id TEXT NOT NULL,
                        full_name TEXT NOT NULL,
                        department TEXT NOT NULL,
                        designation TEXT NOT NULL,
                        email TEXT,
                        phone TEXT,
                        join_date TEXT,
                        salary REAL,
                        status TEXT NOT NULL DEFAULT 'Active',
                        address TEXT,
                        UNIQUE(employee_id, department)
                    )
                    """
                )
                conn.execute(
                    """
                    INSERT OR IGNORE INTO employees_new
                    (id, employee_id, full_name, department, designation, email, phone, join_date, salary, status, address)
                    SELECT id, employee_id, full_name, department, designation, email, phone, join_date, salary, status, address
                    FROM employees
                    """
                )
                conn.execute("DROP TABLE employees")
                conn.execute("ALTER TABLE employees_new RENAME TO employees")
                conn.commit()

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_employees_department ON employees(department)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_employees_name ON employees(full_name)"
        )
        conn.commit()
    finally:
        conn.close()
