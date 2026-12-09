from __future__ import annotations

import sqlite3
from datetime import date

from database import get_connection
from utils import clean_text, parse_salary, title_case_name, valid_email, validate_name, validate_phone

DEPARTMENTS = [
    "Software Development",
    "Web Development",
    "Mobile App Development",
    "Quality Assurance (QA)",
    "DevOps & Cloud",
    "IT Support",
    "Cybersecurity",
    "Data Science & AI",
    "UI/UX Design",
    "Database Administration",
    "Human Resources (HR)",
    "Finance & Administration",
]
STATUSES = ["Active", "Inactive"]

def get_all_employees(search: str = "", department: str = "All", status: str = "All"):
    where = ["1 = 1"]
    params: list = []
    search = (search or "").strip()
    if department and department != "All":
        where.append("department = ?")
        params.append(department)
    if status and status != "All":
        where.append("status = ?")
        params.append(status)
    if search:
        like = f"%{search.lower()}%"
        where.append(
            "(LOWER(employee_id) LIKE ? OR LOWER(full_name) LIKE ? OR LOWER(designation) LIKE ? OR LOWER(COALESCE(email,'')) LIKE ? OR COALESCE(phone,'') LIKE ?)"
        )
        params.extend([like, like, like, like, f"%{search}%"])
    conn = get_connection()
    try:
        return conn.execute(
            f"""
            SELECT id, employee_id, full_name, department, designation, email, phone, join_date, salary, status, address
            FROM employees
            WHERE {' AND '.join(where)}
            ORDER BY LOWER(full_name), employee_id
            """,
            params,
        ).fetchall()
    finally:
        conn.close()

def get_employee(employee_db_id: int):
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT id, employee_id, full_name, department, designation, email, phone, join_date, salary, status, address
            FROM employees WHERE id = ?
            """,
            (employee_db_id,),
        ).fetchone()
    finally:
        conn.close()

def get_employee_by_code(employee_id: str):
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT id, employee_id, full_name, department, designation, email, phone, join_date, salary, status, address
            FROM employees WHERE LOWER(employee_id) = LOWER(?)
            """,
            ((employee_id or "").strip(),),
        ).fetchone()
    finally:
        conn.close()

def get_employee_count() -> int:
    conn = get_connection()
    try:
        return conn.execute("SELECT COUNT(*) FROM employees").fetchone()[0]
    finally:
        conn.close()

def _validate_employee(data: dict) -> tuple[bool, str]:
    employee_id = clean_text(data.get("employee_id", ""))
    if not employee_id:
        return False, "Employee ID is required."
    if len(employee_id) > 20:
        return False, "Employee ID cannot be longer than 20 characters."

    ok, msg = validate_name(data.get("full_name", ""), "Full name")
    if not ok:
        return False, msg

    department = clean_text(data.get("department", ""))
    if not department:
        return False, "Department is required."

    designation = clean_text(data.get("designation", ""))
    if not designation:
        return False, "Designation is required."

    email = clean_text(data.get("email", ""))
    if email and not valid_email(email):
        return False, "Please enter a valid email address."

    ok, msg = validate_phone(data.get("phone", ""))
    if not ok:
        return False, msg

    status = clean_text(data.get("status", ""))
    if status not in STATUSES:
        return False, "Please select a valid status."

    join_date = data.get("join_date")
    if join_date:
        if isinstance(join_date, str):
            try:
                date.fromisoformat(join_date)
            except ValueError:
                return False, "Join date is invalid."
        elif not isinstance(join_date, date):
            return False, "Join date is invalid."
        if (join_date if isinstance(join_date, date) else date.fromisoformat(join_date)) > date.today():
            return False, "Join date cannot be in the future."

    ok, _, msg = parse_salary(str(data.get("salary", "")).strip() if data.get("salary") is not None else "")
    if not ok:
        return False, msg

    return True, ""

def _normalize(data: dict) -> dict:
    salary_val = data.get("salary")
    if isinstance(salary_val, str):
        ok, parsed, _ = parse_salary(salary_val)
        salary_val = parsed if ok else None
    elif salary_val == "":
        salary_val = None
    join_date = data.get("join_date")
    if hasattr(join_date, "isoformat"):
        join_date = join_date.isoformat()
    return {
        "employee_id": clean_text(data.get("employee_id", "")).upper(),
        "full_name": title_case_name(data.get("full_name", "")),
        "department": clean_text(data.get("department", "")),
        "designation": title_case_name(data.get("designation", "")),
        "email": clean_text(data.get("email", "")).lower(),
        "phone": clean_text(data.get("phone", "")),
        "join_date": join_date or None,
        "salary": float(salary_val) if salary_val not in (None, "") else None,
        "status": clean_text(data.get("status", "Active")) or "Active",
        "address": title_case_name(data.get("address", "")),
    }

def add_employee(data: dict) -> tuple[bool, str]:
    ok, msg = _validate_employee(data)
    if not ok:
        return False, msg
    row = _normalize(data)
    conn = get_connection()
    try:
        dup = conn.execute(
            "SELECT id FROM employees WHERE LOWER(employee_id)=LOWER(?) AND LOWER(department)=LOWER(?)",
            (row["employee_id"], row["department"]),
        ).fetchone()
        if dup:
            return False, f"Employee ID '{row['employee_id']}' already exists in '{row['department']}'. Please use a different ID for this department."
        conn.execute(
            """
            INSERT INTO employees (employee_id, full_name, department, designation, email, phone, join_date, salary, status, address)
            VALUES (:employee_id, :full_name, :department, :designation, :email, :phone, :join_date, :salary, :status, :address)
            """,
            row,
        )
        conn.commit()
        return True, f"Employee '{row['full_name']}' added successfully."
    except sqlite3.IntegrityError:
        return False, f"Employee ID '{row['employee_id']}' already exists in this department. Please use a different ID."
    except sqlite3.Error as exc:
        return False, f"Unable to add employee: {exc}"
    finally:
        conn.close()

def update_employee(employee_db_id: int, data: dict) -> tuple[bool, str]:
    ok, msg = _validate_employee(data)
    if not ok:
        return False, msg
    row = _normalize(data)
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM employees WHERE id = ?", (employee_db_id,)).fetchone()
        if existing is None:
            return False, "Employee record not found."
        dup = conn.execute(
            "SELECT id FROM employees WHERE LOWER(employee_id)=LOWER(?) AND LOWER(department)=LOWER(?) AND id != ?",
            (row["employee_id"], row["department"], employee_db_id),
        ).fetchone()
        if dup:
            return False, f"Employee ID '{row['employee_id']}' already exists in '{row['department']}'. Please use a different ID for this department."
        conn.execute(
            """
            UPDATE employees
            SET employee_id = :employee_id,
                full_name = :full_name,
                department = :department,
                designation = :designation,
                email = :email,
                phone = :phone,
                join_date = :join_date,
                salary = :salary,
                status = :status,
                address = :address
            WHERE id = :id
            """,
            {**row, "id": employee_db_id},
        )
        conn.commit()
        return True, f"Employee '{row['full_name']}' updated successfully."
    except sqlite3.IntegrityError:
        return False, f"Employee ID '{row['employee_id']}' already exists in this department. Please use a different ID."
    except sqlite3.Error as exc:
        return False, f"Unable to update employee: {exc}"
    finally:
        conn.close()

def delete_employee(employee_db_id: int) -> tuple[bool, str]:
    conn = get_connection()
    try:
        row = conn.execute("SELECT full_name FROM employees WHERE id = ?", (employee_db_id,)).fetchone()
        if row is None:
            return False, "Employee record not found."
        conn.execute("DELETE FROM employees WHERE id = ?", (employee_db_id,))
        conn.commit()
        return True, f"Employee '{row['full_name']}' deleted successfully."
    except sqlite3.Error as exc:
        return False, f"Unable to delete employee: {exc}"
    finally:
        conn.close()

def get_employee_report_rows(department: str = "All", status: str = "All"):
    rows = get_all_employees(search="", department=department, status=status)
    return [dict(r) for r in rows]
