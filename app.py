from __future__ import annotations

import base64
import html
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from database import create_tables
from employee_operations import (
    DEPARTMENTS,
    STATUSES,
    add_employee,
    delete_employee,
    get_all_employees,
    get_employee,
    get_employee_count,
    update_employee,
)
from pdf_report import build_employee_report_pdf, build_individual_employee_pdf
from ui import empty_state, flash, metric_card, page_header, render_html, section_heading, show_flash
from utils import format_date, money

st.set_page_config(
    page_title="Employee Zone",
    page_icon="EZ",
    layout="wide",
    initial_sidebar_state="collapsed",
)

create_tables()

BASE_DIR = Path(__file__).resolve().parent
LOGO_PATH = BASE_DIR / "static" / "employee_zone_logo.png"

def _logo_data_uri() -> str:
    if not LOGO_PATH.exists():
        return ""
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("utf-8")
    return f"data:image/png;base64,{encoded}"

CSS_PATH = BASE_DIR / "static" / "style.css"
try:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

def _nav():
    with st.container(key="top-nav"):
        left, mid, right = st.columns([1.4, 3, 1], vertical_alignment="center")
        with left:
            logo_src = _logo_data_uri()
            logo_html = (
                f'<img src="{logo_src}" class="brand-logo" alt="Employee Zone logo" />'
                if logo_src
                else '<div class="brand-icon">EZ</div>'
            )
            render_html(
                f"""
                <div class="brand-mark">
                    {logo_html}
                    <div class="brand-text">
                        <div class="brand-name">Employee Zone</div>
                        <div class="brand-tag">Professional HR management workspace</div>
                    </div>
                </div>
                """
            )
        with mid:
            items = ["Dashboard", "Employees", "Reports"]
            cols = st.columns(3)
            for col, name in zip(cols, items):
                with col:
                    active = st.session_state.page == name
                    if st.button(name, key=f"nav_{name}", width='stretch', type="primary" if active else "secondary"):
                        st.session_state.page = name
                        for k in ["view_dept","view_detail_select","update_dept","update_select","delete_dept","delete_select","report_dept","report_employee_select"]:
                            if k in st.session_state:
                                del st.session_state[k]
                        st.rerun()
        with right:
            render_html(
                f"""
                <div class="nav-date">
                    <span>Today</span>
                    <strong>{date.today().strftime('%d %b %Y')}</strong>
                </div>
                """
            )

def _render_employee_details(rec: dict) -> None:
    salary_label = "Salary (LPA)" if isinstance(rec.get("salary"), (int, float)) and 0 < float(rec.get("salary") or 0) < 1000 else "Salary"
    items = [
        ("Employee ID", rec.get("employee_id")),
        ("Full Name", rec.get("full_name")),
        ("Department", rec.get("department")),
        ("Designation", rec.get("designation")),
        ("Email", rec.get("email") or "-"),
        ("Phone Number", rec.get("phone") or "-"),
        ("Join Date", format_date(rec.get("join_date"))),
        ("Status", rec.get("status")),
        (salary_label, money(rec.get("salary"))),
        ("Address", rec.get("address") or "-"),
    ]
    rows = []
    for label, value in items:
        val = "-" if value in (None, "") else str(value)
        rows.append(
            '<div class="detail-line">'
            f'<span class="detail-line-label">{html.escape(str(label))}</span>'
            '<span class="detail-line-sep"> - </span>'
            f'<span class="detail-line-value">{html.escape(val)}</span>'
            '</div>'
        )
    render_html(f'<div class="employee-details-card">{"".join(rows)}</div>')
def _employee_form(defaults: dict | None = None, key_prefix: str = "add"):
    d = defaults or {}

    r1c1, r1c2, r1c3 = st.columns(3)
    with r1c1:
        employee_id = st.text_input("Employee ID *", value=d.get("employee_id", ""), placeholder="e.g. EMP001", key=f"{key_prefix}_employee_id")
    with r1c2:
        full_name = st.text_input("Full Name *", value=d.get("full_name", ""), placeholder="Employee full name", key=f"{key_prefix}_full_name")
    with r1c3:
        email = st.text_input("Email", value=d.get("email", ""), placeholder="name@company.com", key=f"{key_prefix}_email")

    r2c1, r2c2, r2c3 = st.columns(3)
    with r2c1:
        phone = st.text_input("Phone Number", value=d.get("phone", ""), placeholder="10-digit number", max_chars=10, key=f"{key_prefix}_phone")
    with r2c2:
        dept_options = DEPARTMENTS
        current_dept = d.get("department")
        if current_dept and current_dept not in DEPARTMENTS:
            dept_options = [current_dept] + DEPARTMENTS
        department = st.selectbox("Department *", dept_options, index=dept_options.index(current_dept) if current_dept in dept_options else 0, key=f"{key_prefix}_department")
    with r2c3:
        designation = st.text_input("Designation *", value=d.get("designation", ""), placeholder="e.g. Software Engineer", key=f"{key_prefix}_designation")

    r3c1, r3c2, r3c3 = st.columns(3)
    with r3c1:
        salary_default = "" if d.get("salary") in (None, "") else str(d.get("salary"))
        salary = st.text_input("Salary (LPA)", value=salary_default, placeholder="e.g. 4.5 LPA", key=f"{key_prefix}_salary")
    with r3c2:
        jd = d.get("join_date")
        jd_val = None
        if jd:
            try:
                jd_val = date.fromisoformat(jd) if isinstance(jd, str) else jd
            except Exception:
                jd_val = None
        join_date = st.date_input("Join Date", value=jd_val, min_value=date(1990,1,1), max_value=date.today(), format="DD/MM/YYYY", key=f"{key_prefix}_join_date")
    with r3c3:
        status = st.selectbox("Status *", STATUSES, index=STATUSES.index(d["status"]) if d.get("status") in STATUSES else 0, key=f"{key_prefix}_status")

    address = st.text_area("Address", value=d.get("address", ""), placeholder="Optional address", height=120, key=f"{key_prefix}_address")

    return {
        "employee_id": employee_id,
        "full_name": full_name,
        "department": department,
        "designation": designation,
        "email": email,
        "phone": phone,
        "join_date": join_date,
        "salary": salary,
        "status": status,
        "address": address,
    }

def _stats(rows):
    total = len(rows)
    active = sum(1 for r in rows if r["status"] == "Active")
    inactive = sum(1 for r in rows if r["status"] == "Inactive")
    depts = len(DEPARTMENTS)
    return total, active, inactive, depts

def dashboard_page():
    rows = [dict(r) for r in get_all_employees()]
    total, active, inactive, depts = _stats(rows)
    page_header(
        "OVERVIEW",
        "Welcome to Employee Zone",
        "",
        "TOTAL EMPLOYEES",
        str(total),
    )
    show_flash()

    cards = [
        ("Total employees", str(total), "All records in the system", "teal"),
        ("Total departments", str(depts), "Total departments in system", "slate"),
        ("Active", str(active), "Currently active employees", "teal"),
        ("Inactive", str(inactive), "No longer active", "rose"),
    ]
    cols = st.columns(4)
    for col, (label, value, note, tone) in zip(cols, cards):
        with col:
            render_html(metric_card(label, value, note, tone))

    st.write("")
    left, right = st.columns([1.5, 1], gap="large")
    with left:
        section_heading("EMPLOYEE RECORDS", "Employee directory snapshot", "Department-wise employee records from the system.")
        selected_dept = st.selectbox("Department", ["All Departments"] + DEPARTMENTS, key="dashboard_dept_snapshot")
        filtered_rows = rows if selected_dept == "All Departments" else [r for r in rows if r.get("department") == selected_dept]
        if not rows:
            empty_state("No employees yet", "Add your first employee from the Employees page to see records here.")
        elif not filtered_rows:
            empty_state("No employees in selected department", "Choose a different department.")
        else:
            df = pd.DataFrame([
                {
                    "Employee ID": r["employee_id"],
                    "Name": r["full_name"],
                    "Department": r["department"],
                    "Designation": r["designation"],
                    "Status": r["status"],
                }
                for r in filtered_rows
            ])
            st.dataframe(df, width='stretch', hide_index=True)
    with right:
        section_heading("DEPARTMENTS", "Department snapshot", "Employee count by department.")
        counts = {dept: 0 for dept in DEPARTMENTS}
        for r in rows:
            d = r.get("department")
            if d in counts:
                counts[d] += 1
        dept_counts = pd.DataFrame([{"Department": dept, "Employees": counts[dept]} for dept in DEPARTMENTS])
        st.dataframe(dept_counts, width='stretch', hide_index=True, height=min(460, 35 * len(dept_counts) + 38))

def _clear_employee_inputs() -> None:
    for key in ["view_dept", "view_detail_select", "update_dept", "update_select", "delete_dept", "delete_select"]:
        if key in st.session_state:
            del st.session_state[key]
    for key in list(st.session_state.keys()):
        sk = str(key)
        if sk.startswith("add_") or sk.startswith("upd_"):
            del st.session_state[key]


def _on_emp_tab_change() -> None:
    _clear_employee_inputs()



def employees_page():
    page_header(
        "EMPLOYEE DIRECTORY",
        "Manage employees",
        "",
        "TOTAL EMPLOYEES",
        str(get_employee_count()),
    )
    show_flash()

    if "emp_tab" not in st.session_state:
        st.session_state.emp_tab = "Search Employee"
    tabs = ["Search Employee", "Add Employee", "Update Employee", "Delete Employee"]
    selected_tab = st.segmented_control(
        "Employee actions",
        tabs,
        selection_mode="single",
        label_visibility="collapsed",
        key="emp_tab",
        on_change=_on_emp_tab_change,
    )
    if not selected_tab:
        selected_tab = st.session_state.get("emp_tab") or "Search Employee"

    if selected_tab == "Search Employee":
        section_heading("SEARCH EMPLOYEE", "Search employee", "Select department, then select employee by ID or name to view details.")
        all_rows = [dict(r) for r in get_all_employees()]
        if not all_rows:
            empty_state("No employees found", "Add a new employee to view details here.")
        else:
            f1, f2 = st.columns(2)
            with f1:
                dept = st.selectbox("Department", ["All"] + DEPARTMENTS, key="view_dept")
            dept_rows = [r for r in all_rows if dept == "All" or r.get("department") == dept]
            with f2:
                options = {f"{r['employee_id']} - {r['full_name']}": r["id"] for r in dept_rows}
                labels = ["Select employee by ID or name"] + list(options.keys())
                if st.session_state.get("view_detail_select") not in labels:
                    st.session_state["view_detail_select"] = labels[0]
                selected_label = st.selectbox("Select employee (ID or Name) *", labels, key="view_detail_select")
            selected_id = options.get(selected_label)

            if not dept_rows:
                empty_state("No employees in selected department", "Choose a different department.")
            elif not selected_id:
                st.info("Please select an employee by ID or name to display the details.")
            else:
                rec = get_employee(selected_id)
                if not rec:
                    st.error("Selected employee record was not found. Please select again.")
                else:
                    rec = dict(rec)
                    _render_employee_details(rec)

    elif selected_tab == "Add Employee":
        section_heading("NEW EMPLOYEE", "Add employee record", "Fill in the details below. Employee ID must be unique within the selected department.")
        st.session_state.setdefault("add_form_ver", 0)
        form_ver = st.session_state.add_form_ver
        with st.form(f"add_employee_form_{form_ver}", clear_on_submit=False):
            data = _employee_form(defaults=None, key_prefix=f"add_{form_ver}")
            submitted = st.form_submit_button("Add Employee", type="primary")
        if submitted:
            ok, msg = add_employee(data)
            if ok:
                _clear_employee_inputs()
                st.session_state.add_form_ver = form_ver + 1
                flash(msg, "success")
                st.rerun()
            else:
                st.error(msg)

    elif selected_tab == "Update Employee":
        section_heading("UPDATE RECORD", "Edit employee details", "Select department, then select employee by ID or name to update.")
        all_rows = [dict(r) for r in get_all_employees()]
        if not all_rows:
            empty_state("No employees to update", "Add an employee first.")
        else:
            f1, f2 = st.columns(2)
            with f1:
                dept = st.selectbox("Department", ["All"] + DEPARTMENTS, key="update_dept")
            dept_rows = [r for r in all_rows if dept == "All" or r.get("department") == dept]
            with f2:
                options = {f"{r['employee_id']} - {r['full_name']}": r["id"] for r in dept_rows}
                labels = ["Select employee by ID or name"] + list(options.keys())
                if st.session_state.get("update_select") not in labels:
                    st.session_state["update_select"] = labels[0]
                selected_label = st.selectbox("Select employee to update (ID or Name) *", labels, key="update_select")
            selected_id = options.get(selected_label)

            if not dept_rows:
                empty_state("No employees in selected department", "Choose a different department.")
            elif not selected_id:
                st.info("Please select an employee by ID or name to update the record.")
            else:
                record = get_employee(selected_id)
                if not record:
                    st.error("Selected employee record was not found. Please select again.")
                else:
                    record = dict(record)

                    st.markdown("#### Current details")
                    d1, d2, d3, d4 = st.columns(4)
                    info = [("Employee ID", record["employee_id"]), ("Name", record["full_name"]), ("Department", record["department"]), ("Status", record["status"])]
                    for col, (k, v) in zip([d1,d2,d3,d4], info):
                        with col:
                            render_html(f"""<div class="mini-info"><span>{k}</span><strong>{v}</strong></div>""")

                    with st.form("update_employee_form"):
                        data = _employee_form(defaults=record, key_prefix=f"upd_{selected_id}")
                        submitted = st.form_submit_button("Save Changes", type="primary")
                    if submitted:
                        ok, msg = update_employee(selected_id, data)
                        if ok:
                            _clear_employee_inputs()
                            flash(msg, "success")
                            st.rerun()
                        else:
                            st.error(msg)

    elif selected_tab == "Delete Employee":
        section_heading("REMOVE RECORD", "Delete employee", "Select department, then select employee by ID or name to delete.")
        all_rows = [dict(r) for r in get_all_employees()]
        if not all_rows:
            empty_state("No employees to delete", "There are no employee records in the system.")
        else:
            f1, f2 = st.columns(2)
            with f1:
                dept = st.selectbox("Department", ["All"] + DEPARTMENTS, key="delete_dept")
            dept_rows = [r for r in all_rows if dept == "All" or r.get("department") == dept]
            with f2:
                options = {f"{r['employee_id']} - {r['full_name']}": r["id"] for r in dept_rows}
                labels = ["Select employee by ID or name"] + list(options.keys())
                if st.session_state.get("delete_select") not in labels:
                    st.session_state["delete_select"] = labels[0]
                selected_label = st.selectbox("Select employee to delete (ID or Name) *", labels, key="delete_select")
            selected_id = options.get(selected_label)

            if not dept_rows:
                empty_state("No employees in selected department", "Choose a different department.")
            elif not selected_id:
                st.info("Please select an employee by ID or name to delete the record.")
            else:
                record = get_employee(selected_id)
                if not record:
                    st.error("Selected employee record was not found. Please select again.")
                else:
                    record = dict(record)

                    render_html(
                        f"""
                        <div class="danger-card">
                            <div class="danger-title">You are about to delete this record</div>
                            <div class="danger-grid">
                                <div><span>Employee ID</span><strong>{record['employee_id']}</strong></div>
                                <div><span>Name</span><strong>{record['full_name']}</strong></div>
                                <div><span>Department</span><strong>{record['department']}</strong></div>
                                <div><span>Designation</span><strong>{record['designation']}</strong></div>
                            </div>
                        </div>
                        """
                    )
                    confirm = st.checkbox("I understand this will permanently delete this employee record.", key=f"confirm_del_{selected_id}")
                    if st.button("Delete Employee", type="primary", disabled=not confirm, key="delete_btn"):
                        ok, msg = delete_employee(selected_id)
                        if ok:
                            _clear_employee_inputs()
                            flash(msg, "success")
                            st.rerun()
                        else:
                            st.error(msg)

def reports_page():
    page_header(
        "REPORTS",
        "Employee report",
        "",
        "TOTAL EMPLOYEES",
        str(get_employee_count()),
    )
    show_flash()

    section_heading("SEARCH EMPLOYEE", "Select employee for report", "Select department, then select employee by ID or name to generate the report.")
    all_rows = [dict(r) for r in get_all_employees()]
    if not all_rows:
        empty_state("No employees found", "Add an employee first to generate a report.")
        return

    f1, f2 = st.columns(2)
    with f1:
        dept = st.selectbox("Department", ["All"] + DEPARTMENTS, key="report_dept")
    dept_rows = [r for r in all_rows if dept == "All" or r.get("department") == dept]
    with f2:
        options = {f"{r['employee_id']} - {r['full_name']}": r["id"] for r in dept_rows}
        labels = ["Select employee by ID or name"] + list(options.keys())
        if st.session_state.get("report_employee_select") not in labels:
            st.session_state["report_employee_select"] = labels[0]
        selected_label = st.selectbox("Select employee (ID or Name) *", labels, key="report_employee_select")
    selected_id = options.get(selected_label)

    if not dept_rows:
        empty_state("No employees in selected department", "Choose a different department.")
        return
    if not selected_id:
        st.info("Please select an employee by ID or name to generate the report.")
        return

    rec = get_employee(selected_id)
    if not rec:
        st.error("Selected employee record was not found. Please select again.")
        return

    rec = dict(rec)

    st.write("")
    _render_employee_details(rec)

    st.write("")
    emp_pdf = build_individual_employee_pdf(rec)
    safe_id = "".join(ch if ch.isalnum() or ch in ("-", "_") else "-" for ch in str(rec.get("employee_id") or "employee"))
    st.download_button(
        "Download Employee PDF Report",
        data=emp_pdf,
        file_name=f"employee_profile_{safe_id}_{date.today().isoformat()}.pdf",
        mime="application/pdf",
        type="primary",
        key=f"report_dl_emp_{rec['id']}",
    )

_nav()
st.markdown('<div class="page-wrap">', unsafe_allow_html=True)
page = st.session_state.page
if page == "Dashboard":
    dashboard_page()
elif page == "Employees":
    employees_page()
elif page == "Reports":
    reports_page()
else:
    st.session_state.page = "Dashboard"
    st.rerun()
st.markdown('</div>', unsafe_allow_html=True)
