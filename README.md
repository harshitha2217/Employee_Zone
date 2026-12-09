# Employee Management System

A simple Streamlit-based Employee Management System with full CRUD operations and a downloadable PDF report.

## Features
- Dashboard overview (total/active/on-leave/inactive counts and department snapshot)
- Employee CRUD (Add, View/Search/Filter, Update, Delete)
- PDF employee report with filters (department/status)
- SQLite storage (`employee_management.db`)

## Project Structure
- `app.py` - Streamlit app (UI and pages)
- `database.py` - SQLite connection and table creation
- `employee_operations.py` - employee CRUD and query logic
- `pdf_report.py` - PDF report generation
- `ui.py` - small UI helpers
- `utils.py` - validation/format helpers
- `static/style.css` - custom styling

## Run locally
```bash
# from this folder
./env/Scripts/python.exe -m pip install -r requirements.txt
./env/Scripts/python.exe -m streamlit run app.py
```

The app stores data in `employee_management.db` in the project folder by default.
You can override the DB location with the `EMPLOYEE_DB` environment variable.


