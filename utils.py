from __future__ import annotations

import re
from datetime import date, datetime

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def today_iso() -> str:
    return date.today().isoformat()

def format_date(value) -> str:
    if value is None or value == "":
        return "-"
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value)
        except ValueError:
            return value
    if isinstance(value, (date, datetime)):
        return value.strftime("%d %b %Y")
    return str(value)

def clean_text(value: str) -> str:
    return " ".join((value or "").strip().split())

def title_case_name(value: str) -> str:
    value = clean_text(value)
    return value.title() if value else ""

def valid_email(email: str) -> bool:
    email = (email or "").strip()
    return bool(email) and bool(EMAIL_PATTERN.match(email))

def validate_phone(phone: str) -> tuple[bool, str]:
    phone = (phone or "").strip()
    if not phone:
        return True, ""
    if not phone.isdigit():
        return False, "Phone number must contain digits only."
    if len(phone) != 10:
        return False, "Phone number must be exactly 10 digits."
    return True, ""

def validate_name(name: str, label: str = "Name") -> tuple[bool, str]:
    name = clean_text(name)
    if not name:
        return False, f"{label} is required."
    if len(name) < 2:
        return False, f"{label} must be at least 2 characters."
    return True, ""

def parse_salary(value: str) -> tuple[bool, float | None, str]:
    raw = (value or "").strip()
    if not raw:
        return True, None, ""
    cleaned = raw.replace(",", "").replace("₹", "").replace("Rs.", "").replace("rs.", "").strip()
    cleaned = re.sub(r"\s*(lpa|lac|lacs|lakh|lakhs)\s*$", "", cleaned, flags=re.IGNORECASE).strip()
    try:
        amount = float(cleaned)
    except ValueError:
        return False, None, "Salary must be a valid number (e.g. 4.5 or 4.5 LPA)."
    if amount < 0:
        return False, None, "Salary cannot be negative."
    return True, amount, ""

def money(value) -> str:
    if value is None or value == "":
        return "-"
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return str(value)
    if 0 < amount < 1000:
        formatted = f"{amount:.2f}".rstrip("0").rstrip(".")
        return f"{formatted} LPA"
    return f"Rs. {amount:,.2f}"
